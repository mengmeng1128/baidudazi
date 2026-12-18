import { createRouter, createWebHashHistory, type RouteRecordRaw } from 'vue-router'
import BasicLayout from '@/layouts/BasicLayout.vue'
import { HOME_BY_ROLE, useUserStore } from '@/stores/user'

/**
 * 路由约定：
 * - 三个角色各占一个路径前缀（/student、/teacher、/admin），一套工程、一份构建产物；
 * - 守卫只做"体验层隔离"，真正的权限边界在后端 require_roles + 资源归属校验；
 * - hash 模式：刷新/静态托管都不需要服务端 rewrite。
 */
const routes: RouteRecordRaw[] = [
  // 根路径直接进演示入口：把链接发给老师/评委，点开即进入（见 DemoEntryView）
  { path: '/', redirect: '/demo' },
  {
    path: '/demo',
    name: 'demo',
    component: () => import('@/views/auth/DemoEntryView.vue'),
    meta: { public: true, title: '演示入口' },
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/auth/RegisterView.vue'),
    meta: { public: true, title: '注册' },
  },
  {
    path: '/student',
    component: BasicLayout,
    meta: { role: 'student' },
    children: [
      { path: '', redirect: '/student/home' },
      {
        path: 'home',
        name: 'student-home',
        component: () => import('@/views/student/HomeView.vue'),
        meta: { title: '我的首页', role: 'student' },
      },
      {
        path: 'courses',
        name: 'student-courses',
        component: () => import('@/views/student/CoursesView.vue'),
        meta: { title: '选课中心', role: 'student' },
      },
      {
        path: 'assignments',
        name: 'student-assignments',
        component: () => import('@/views/student/AssignmentsView.vue'),
        meta: { title: '我的作业', role: 'student' },
      },
      {
        path: 'assignments/:id(\\d+)',
        name: 'student-assignment-detail',
        component: () => import('@/views/student/AssignmentDetailView.vue'),
        meta: { title: '作业详情', role: 'student' },
      },
      {
        path: 'mood',
        name: 'student-mood',
        component: () => import('@/views/student/MoodTreeView.vue'),
        meta: { title: '情绪树洞', role: 'student' },
      },
      {
        path: 'videos',
        name: 'student-videos',
        component: () => import('@/views/student/VideosView.vue'),
        meta: { title: '课程视频', role: 'student' },
      },
      {
        path: 'resources',
        name: 'student-resources',
        component: () => import('@/views/student/ResourcesView.vue'),
        meta: { title: '课程资料', role: 'student' },
      },
      {
        path: 'drawing',
        name: 'student-drawing',
        component: () => import('@/views/student/DrawingView.vue'),
        meta: { title: '在线画图', role: 'student' },
      },
      {
        path: 'classroom',
        name: 'student-classroom',
        component: () => import('@/views/student/ClassroomView.vue'),
        meta: { title: '班级空间', role: 'student' },
      },
      {
        path: 'prestudy',
        name: 'student-prestudy',
        component: () => import('@/views/student/PrestudyView.vue'),
        meta: { title: '课前预习', role: 'student' },
      },
      {
        path: 'grades',
        name: 'student-grades',
        component: () => import('@/views/student/GradesView.vue'),
        meta: { title: '成绩与学情', role: 'student' },
      },
      {
        path: 'focus',
        name: 'student-focus',
        component: () => import('@/views/student/FocusView.vue'),
        meta: { title: '专注萌宠', role: 'student' },
      },
      {
        path: 'pet',
        name: 'student-pet',
        component: () => import('@/views/student/PetView.vue'),
        meta: { title: '我的萌宠', role: 'student' },
      },
      {
        path: 'assistant',
        name: 'student-assistant',
        component: () => import('@/views/common/AssistantView.vue'),
        meta: { title: 'AI 助教', role: 'student' },
      },
    ],
  },
  {
    path: '/teacher',
    component: BasicLayout,
    meta: { role: 'teacher' },
    children: [
      { path: '', redirect: '/teacher/home' },
      {
        path: 'home',
        name: 'teacher-home',
        component: () => import('@/views/teacher/HomeView.vue'),
        meta: { title: '工作台', role: 'teacher' },
      },
      {
        path: 'courses',
        name: 'teacher-courses',
        component: () => import('@/views/teacher/CoursesView.vue'),
        meta: { title: '我的课程', role: 'teacher' },
      },
      {
        path: 'courses/new',
        name: 'teacher-course-new',
        component: () => import('@/views/teacher/CourseFormView.vue'),
        meta: { title: '新建课程', role: 'teacher' },
      },
      {
        path: 'courses/:id(\\d+)',
        name: 'teacher-course-detail',
        component: () => import('@/views/teacher/CourseDetailView.vue'),
        meta: { title: '课程详情', role: 'teacher' },
      },
      {
        path: 'courses/:id(\\d+)/classroom',
        name: 'teacher-course-classroom',
        component: () => import('@/views/teacher/ClassroomView.vue'),
        meta: { title: '班级空间', role: 'teacher' },
      },
      {
        path: 'courses/:id(\\d+)/drawings',
        name: 'teacher-course-drawings',
        component: () => import('@/views/teacher/DrawingsView.vue'),
        meta: { title: '在线评图', role: 'teacher' },
      },
      {
        path: 'courses/:id(\\d+)/mood',
        name: 'teacher-course-mood',
        component: () => import('@/views/teacher/MoodView.vue'),
        meta: { title: '班级树洞', role: 'teacher' },
      },
      {
        path: 'courses/:id(\\d+)/profiles',
        name: 'teacher-course-profiles',
        component: () => import('@/views/teacher/ProfilesView.vue'),
        meta: { title: '学生画像', role: 'teacher' },
      },
      {
        path: 'courses/:id(\\d+)/groups',
        name: 'teacher-course-groups',
        component: () => import('@/views/teacher/ClassGroupsView.vue'),
        meta: { title: '班级分组', role: 'teacher' },
      },
      {
        path: 'courses/:id(\\d+)/prestudy',
        name: 'teacher-course-prestudy',
        component: () => import('@/views/teacher/PrestudyView.vue'),
        meta: { title: '课前预习', role: 'teacher' },
      },
      {
        path: 'courses/:id(\\d+)/videos',
        name: 'teacher-course-videos',
        component: () => import('@/views/teacher/VideosView.vue'),
        meta: { title: '课程视频', role: 'teacher' },
      },
      {
        path: 'courses/:id(\\d+)/resources',
        name: 'teacher-course-resources',
        component: () => import('@/views/teacher/ResourcesView.vue'),
        meta: { title: '课程资料', role: 'teacher' },
      },
      {
        path: 'assignments',
        name: 'teacher-assignments',
        component: () => import('@/views/teacher/AssignmentsView.vue'),
        meta: { title: '作业管理', role: 'teacher' },
      },
      {
        path: 'assignments/:id(\\d+)/submissions',
        name: 'teacher-submissions',
        component: () => import('@/views/teacher/SubmissionReviewView.vue'),
        meta: { title: '批阅作业', role: 'teacher' },
      },
      {
        path: 'grades',
        name: 'teacher-grades',
        component: () => import('@/views/teacher/CourseGradesView.vue'),
        meta: { title: '成绩录入', role: 'teacher' },
      },
      // 教师端一级入口：进页后自动选中第一门课并跳转到对应课程子页面
      {
        path: 'prestudy',
        name: 'teacher-prestudy',
        component: () => import('@/views/teacher/CourseGateView.vue'),
        meta: { title: '课前预习', role: 'teacher', feature: 'prestudy' },
      },
      {
        path: 'classroom',
        name: 'teacher-classroom',
        component: () => import('@/views/teacher/CourseGateView.vue'),
        meta: { title: '班级空间', role: 'teacher', feature: 'classroom' },
      },
      {
        path: 'drawings',
        name: 'teacher-drawings',
        component: () => import('@/views/teacher/CourseGateView.vue'),
        meta: { title: '在线评图', role: 'teacher', feature: 'drawings' },
      },
      {
        path: 'videos',
        name: 'teacher-videos',
        component: () => import('@/views/teacher/CourseGateView.vue'),
        meta: { title: '课程视频', role: 'teacher', feature: 'videos' },
      },
      {
        path: 'resources',
        name: 'teacher-resources',
        component: () => import('@/views/teacher/CourseGateView.vue'),
        meta: { title: '课程资料', role: 'teacher', feature: 'resources' },
      },
      {
        path: 'mood',
        name: 'teacher-mood',
        component: () => import('@/views/teacher/CourseGateView.vue'),
        meta: { title: '情绪树洞', role: 'teacher', feature: 'mood' },
      },
      {
        path: 'profiles',
        name: 'teacher-profiles',
        component: () => import('@/views/teacher/CourseGateView.vue'),
        meta: { title: '学生画像', role: 'teacher', feature: 'profiles' },
      },
      {
        path: 'groups',
        name: 'teacher-groups',
        component: () => import('@/views/teacher/CourseGateView.vue'),
        meta: { title: '班级分组', role: 'teacher', feature: 'groups' },
      },
      {
        path: 'assistant',
        name: 'teacher-assistant',
        component: () => import('@/views/common/AssistantView.vue'),
        meta: { title: 'AI 助教', role: 'teacher' },
      },
    ],
  },
  {
    path: '/admin',
    component: BasicLayout,
    meta: { role: 'admin' },
    children: [
      { path: '', redirect: '/admin/home' },
      {
        path: 'home',
        name: 'admin-home',
        component: () => import('@/views/admin/HomeView.vue'),
        meta: { title: '教务概览', role: 'admin' },
      },
      {
        path: 'audits',
        name: 'admin-audits',
        component: () => import('@/views/admin/AuditsView.vue'),
        meta: { title: '课程审核', role: 'admin' },
      },
      {
        path: 'mood',
        name: 'admin-mood',
        component: () => import('@/views/admin/MoodReviewView.vue'),
        meta: { title: '树洞审核', role: 'admin' },
      },
      {
        path: 'identities',
        name: 'admin-identities',
        component: () => import('@/views/admin/IdentityReviewView.vue'),
        meta: { title: '身份审核', role: 'admin' },
      },
      {
        path: 'comments',
        name: 'admin-comments',
        component: () => import('@/views/admin/CommentReviewView.vue'),
        meta: { title: '评论审核', role: 'admin' },
      },
      {
        path: 'assistant',
        name: 'admin-assistant',
        component: () => import('@/views/common/AssistantView.vue'),
        meta: { title: 'AI 助教', role: 'admin' },
      },
    ],
  },
  {
    path: '/403',
    name: 'forbidden',
    component: () => import('@/views/common/ForbiddenView.vue'),
    meta: { public: true, title: '无权限' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/common/NotFoundView.vue'),
    meta: { public: true, title: '页面不存在' },
  },
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

router.beforeEach((to) => {
  const store = useUserStore()
  const appTitle = 'AI 赋能高校教育系统'
  document.title = to.meta.title ? `${to.meta.title} · ${appTitle}` : appTitle

  if (to.meta.public) {
    // 已登录用户访问登录页/注册页：直接送回本角色首页
    if ((to.path === '/login' || to.path === '/register') && store.isLoggedIn && store.user) {
      return HOME_BY_ROLE[store.user.role]
    }
    return true
  }

  if (!store.isLoggedIn || !store.user) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }

  // 角色前缀校验：学生访问 /admin/** 一律 403（前端体验层）
  const prefix = to.path.split('/')[1]
  if (prefix !== store.user.role) {
    return '/403'
  }

  return true
})

export default router