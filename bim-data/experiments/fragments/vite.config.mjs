import { fileURLToPath } from 'node:url'

export default {
  root: fileURLToPath(new URL('.', import.meta.url)),
  publicDir: fileURLToPath(new URL('../../../.runtime/fragments', import.meta.url)),
  server: { host: '127.0.0.1', port: 8024, strictPort: true },
  build: { outDir: 'dist', emptyOutDir: true },
}
