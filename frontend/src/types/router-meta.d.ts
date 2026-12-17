/**
 * vue-router 的类型增强。
 * 必须是「模块」（文件内有 import），否则 declare module 'vue-router' 会整块覆盖
 * vue-router 的原始类型声明，导致 useRoute 等导出消失（TS2305）。
 */
import 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    /** true 表示无需登录即可访问（登录页、403、404） */
    public?: boolean
    /** 页面标题，用于 document.title */
    title?: string
    /** 该路由组所属角色前缀，守卫据此判断越权 */
    role?: 'student' | 'teacher' | 'admin'
  }
}