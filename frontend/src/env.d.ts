/// <reference types="vite/client" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<Record<string, unknown>, Record<string, unknown>, unknown>
  export default component
}

/* vue-router 的 RouteMeta 增强放在 src/types/router-meta.d.ts。
   本文件是脚本文件（无 import），若在此写 declare module 'vue-router'
   会把 vue-router 整体替换成只有 RouteMeta 的模块，导致 TS2305。 */