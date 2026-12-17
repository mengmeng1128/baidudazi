import { fileURLToPath, URL } from 'node:url'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    port: 5173,
    host: '0.0.0.0',
    // 允许通过隧道域名（trycloudflare / loca.lt 等）访问，否则 Vite 会拦 Host
    allowedHosts: true,
    proxy: {
      // 前端只调 /api/v1/**，开发期由 Vite 转发到 FastAPI，避免 CORS 与写死域名
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      // 上传的图片 / 视频由 FastAPI 静态托管，开发期同样走代理（手机访问也能取到）
      '/uploads': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
})