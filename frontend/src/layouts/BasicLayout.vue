<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { HOME_BY_ROLE, useUserStore, type Role } from '@/stores/user'

interface NavItem {
  label: string
  path: string
  /** ready=false 表示该模块尚未实现（D2 上线），点击给提示而不跳转 */
  ready: boolean
}

const store = useUserStore()
const route = useRoute()
const router = useRouter()

const ROLE_LABEL: Record<Role, string> = {
  student: '学生',
  teacher: '教师',
  admin: '教务管理员',
}

/** 底部/侧栏导航：固定 4 项，助教走全局浮球（D2），不占 Tab 位 */
const NAV_BY_ROLE: Record<Role, NavItem[]> = {
  student: [
    { label: '首页', path: '/student/home', ready: true },
    { label: '选课', path: '/student/courses', ready: true },
    { label: '作业', path: '/student/assignments', ready: true },
    { label: '预习', path: '/student/prestudy', ready: true },
    { label: '班级', path: '/student/classroom', ready: true },
    { label: '画图', path: '/student/drawing', ready: true },
    { label: '视频', path: '/student/videos', ready: true },
    { label: '树洞', path: '/student/mood', ready: true },
    { label: '成绩', path: '/student/grades', ready: true },
    { label: '专注', path: '/student/focus', ready: true },
    { label: '萌宠', path: '/student/pet', ready: true },
  ],
  teacher: [
    { label: '工作台', path: '/teacher/home', ready: true },
    { label: '课程', path: '/teacher/courses', ready: true },
    { label: '作业', path: '/teacher/assignments', ready: true },
    { label: '成绩', path: '/teacher/grades', ready: true },
    { label: '预习', path: '/teacher/prestudy', ready: true },
    { label: '班级', path: '/teacher/classroom', ready: true },
    { label: '画图', path: '/teacher/drawings', ready: true },
    { label: '视频', path: '/teacher/videos', ready: true },
    { label: '树洞', path: '/teacher/mood', ready: true },
    { label: '画像', path: '/teacher/profiles', ready: true },
    { label: '分组', path: '/teacher/groups', ready: true },
  ],
  admin: [
    { label: '概览', path: '/admin/home', ready: true },
    { label: '审核', path: '/admin/audits', ready: true },
    { label: '树洞审核', path: '/admin/mood', ready: true },
    { label: '身份审核', path: '/admin/identities', ready: true },
    { label: '评论审核', path: '/admin/comments', ready: true },
    { label: '我的', path: '/admin/profile', ready: false },
  ],
}

const role = computed<Role>(() => store.user?.role ?? 'student')
const items = computed<NavItem[]>(() => NAV_BY_ROLE[role.value])
/** 手机底部 Tab 固定 4 项（学生第 5 项"专注"从首页卡片进入，避免 Tab 挤压） */
const tabItems = computed<NavItem[]>(() => items.value.slice(0, 4))
const activePath = computed(() => route.path)
const home = computed(() => HOME_BY_ROLE[role.value])

function pick(item: NavItem) {
  if (!item.ready) {
    ElMessage.info(`「${item.label}」在 D2 上线，届时接通真实数据`)
    return
  }
  router.push(item.path)
}

async function handleLogout() {
  try {
    await ElMessageBox.confirm('退出后需要重新登录，确定吗？', '退出登录', {
      confirmButtonText: '退出',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  await store.logout()
  router.replace('/login')
}
</script>

<template>
  <div class="layout">
    <header class="layout__header">
      <div class="brand" @click="router.push(home)">
        <span class="brand__dot" />
        <span class="brand__text">知衡教务</span>
      </div>
      <div class="operator">
        <el-tag size="small" effect="plain" type="warning">{{ ROLE_LABEL[role] }}</el-tag>
        <span class="operator__name">{{ store.user?.real_name ?? '未登录' }}</span>
        <el-button link type="danger" size="small" @click="handleLogout">退出</el-button>
      </div>
    </header>

    <div class="layout__body">
      <!-- 桌面端侧栏 -->
      <aside class="layout__aside">
        <nav>
          <button
            v-for="item in items"
            :key="item.path"
            class="aside-item"
            :class="{ 'aside-item--active': activePath === item.path, 'aside-item--todo': !item.ready }"
            type="button"
            @click="pick(item)"
          >
            {{ item.label }}
            <span v-if="!item.ready" class="aside-item__hint">D2</span>
          </button>
        </nav>
        <p class="jw-muted" style="margin-top: 24px">
          D1 骨架：仅登录与角色隔离已接通，其余模块按顺序上线。
        </p>
      </aside>

      <main class="layout__main">
        <router-view />
      </main>
    </div>

    <!-- 手机端底部 Tab -->
    <!-- 助教全局浮球：三角色都可进入（D2 后半）；助手页自身不显示，否则手机宽度下会压住"发送" -->
    <button
      v-if="!route.path.endsWith('/assistant')"
      class="assistant-fab"
      type="button"
      :title="`AI 助教`"
      @click="router.push(`/${role}/assistant`)"
    >
      <span class="assistant-fab__dot" />
      助教
    </button>

    <nav class="layout__tabbar">
      <button
        v-for="item in tabItems"
        :key="`tab-${item.path}`"
        class="tabbar-item"
        :class="{ 'tabbar-item--active': activePath === item.path, 'tabbar-item--todo': !item.ready }"
        type="button"
        @click="pick(item)"
      >
        {{ item.label }}
      </button>
    </nav>
  </div>
</template>

<style scoped>
.layout {
  min-height: 100%;
  display: flex;
  flex-direction: column;
}

.layout__header {
  height: 56px;
  flex: 0 0 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
  background: var(--jw-surface);
  border-bottom: 1px solid var(--jw-border);
  position: sticky;
  top: 0;
  z-index: 10;
}

.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}

.brand__dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--jw-primary);
}

.brand__text {
  font-weight: 600;
  letter-spacing: 0.5px;
}

.operator {
  display: flex;
  align-items: center;
  gap: 8px;
}

.operator__name {
  font-size: 14px;
  color: var(--jw-muted);
}

.layout__body {
  flex: 1;
  display: flex;
  min-height: 0;
}

.layout__aside {
  width: 180px;
  flex: 0 0 180px;
  padding: 16px 12px;
  border-right: 1px solid var(--jw-border);
  background: var(--jw-surface);
}

.aside-item {
  width: 100%;
  height: 44px;
  margin-bottom: 6px;
  padding: 0 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border: none;
  border-radius: 10px;
  background: transparent;
  font-size: 15px;
  color: var(--jw-ink);
  cursor: pointer;
  text-align: left;
}

.aside-item:hover {
  background: #f3ede4;
}

.aside-item--active {
  background: #f6e7dd;
  color: var(--jw-primary);
  font-weight: 600;
}

.aside-item--todo {
  color: #b9b1a7;
}

.aside-item__hint {
  font-size: 11px;
  border: 1px solid var(--jw-border);
  border-radius: 6px;
  padding: 0 4px;
  color: #b9b1a7;
}

.layout__main {
  flex: 1;
  min-width: 0;
  overflow: auto;
}

.layout__tabbar {
  display: none;
}

.assistant-fab {
  position: fixed;
  right: 16px;
  bottom: calc(24px + env(safe-area-inset-bottom));
  z-index: 30;
  display: flex;
  align-items: center;
  gap: 6px;
  height: 44px;
  padding: 0 16px;
  border: 1px solid #e5c9b6;
  border-radius: 22px;
  background: #fdf1e7;
  color: var(--jw-primary);
  font-size: 14px;
  font-weight: 600;
  box-shadow: 0 6px 16px rgba(140, 90, 50, 0.18);
  cursor: pointer;
}

.assistant-fab__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--jw-primary);
}

@media (max-width: 767px) {
  .assistant-fab {
    bottom: calc(var(--jw-tabbar-height) + 16px + env(safe-area-inset-bottom));
  }

  .layout__aside {
    display: none;
  }

  .layout__tabbar {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    height: var(--jw-tabbar-height);
    background: var(--jw-surface);
    border-top: 1px solid var(--jw-border);
    padding-bottom: env(safe-area-inset-bottom);
    z-index: 20;
  }

  .tabbar-item {
    border: none;
    background: transparent;
    font-size: 13px;
    color: var(--jw-muted);
    min-height: 48px;
    cursor: pointer;
  }

  .tabbar-item--active {
    color: var(--jw-primary);
    font-weight: 600;
  }

  .tabbar-item--todo {
    color: #c3bcb3;
  }
}
</style>