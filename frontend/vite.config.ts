import { fileURLToPath, URL } from 'node:url'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  build: {
    // 把大依赖拆成独立 chunk：首屏只等主包，three 只在树洞页加载；老包可长期命中浏览器缓存
    rollupOptions: {
      output: {
        manualChunks(id: string) {
          if (!id.includes('node_modules')) return
          if (id.includes('three')) return 'three'
          if (id.includes('element-plus') || id.includes('@element-plus')) return 'element-plus'
          if (id.includes('vue') || id.includes('pinia')) return 'vue-vendor'
          return 'vendor'
        },
      },
    },
    chunkSizeWarningLimit: 1200,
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