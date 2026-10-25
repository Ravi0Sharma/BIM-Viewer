"""Immutable local blobs with an optional shared S3 backing store.

The local path is a disposable cache when S3 is configured. Credentials remain
in the standard server environment and are never serialized into app records.
"""
import hashlib
import os
from pathlib import Path, PurePosixPath
import uuid


class BlobStore:
    def __init__(self, root, client=None, bucket=None):
        self.root = Path(root).resolve()
        self.bucket = bucket if bucket is not None else os.getenv('WORKSPACE_S3_BUCKET', '')
        self.prefix = os.getenv('WORKSPACE_S3_PREFIX', 'workspace').strip('/')
        self.client = client
        if self.bucket and self.client is None:
            import boto3
            self.client = boto3.client('s3', endpoint_url=os.getenv('WORKSPACE_S3_ENDPOINT') or None,
                                       region_name=os.getenv('AWS_REGION') or 'eu-north-1')

    def _path(self, key):
        parsed = PurePosixPath(key)
        if not key or parsed.is_absolute() or '..' in parsed.parts or '\\' in key:
            raise ValueError('Invalid blob key')
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError('Blob path escapes storage root')
        return path

    def _remote(self, key):
        return f'{self.prefix}/{key}' if self.prefix else key

    def publish(self, key):
        path = self._path(key)
        # Artifacts, like uploads, must reach disk before a DB row exposes them.
        with path.open('rb') as content:
            os.fsync(content.fileno())
        if not self.bucket:
            return path
        with path.open('rb') as content:
            checksum = hashlib.file_digest(content, 'sha256').hexdigest()
        try:
            with path.open('rb') as content:
                self.client.put_object(Bucket=self.bucket, Key=self._remote(key), Body=content,
                                       Metadata={'sha256': checksum}, IfNoneMatch='*')
        except Exception as error:
            code = getattr(error, 'response', {}).get('Error', {}).get('Code')
            if code not in ('PreconditionFailed', '412', 'ConditionalRequestConflict'):
                raise
            head = self.client.head_object(Bucket=self.bucket, Key=self._remote(key))
            if head.get('Metadata', {}).get('sha256') != checksum:
                raise ValueError('Immutable blob key already contains different bytes') from error
        return path

    def path(self, key, checksum=None):
        path = self._path(key)
        if not path.is_file():
            if not self.bucket:
                raise FileNotFoundError(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.part')
            try:
                self.client.download_file(self.bucket, self._remote(key), str(temporary))
                if checksum:
                    with temporary.open('rb') as content:
                        if hashlib.file_digest(content, 'sha256').hexdigest() != checksum:
                            raise ValueError('Downloaded blob checksum does not match its version')
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
        if checksum:
            with path.open('rb') as content:
                if hashlib.file_digest(content, 'sha256').hexdigest() != checksum:
                    raise ValueError('Stored blob checksum does not match its version')
        return path


def blobs(database):
    return BlobStore(database.root)
