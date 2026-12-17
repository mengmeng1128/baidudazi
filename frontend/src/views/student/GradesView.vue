<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { gradeApi, type AlertItem, type MyGradeSummary } from '@/api/teaching'

const summary = ref<MyGradeSummary | null>(null)
const alerts = ref<AlertItem[]>([])
const threshold = ref(60)
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const [my, warning] = await Promise.all([gradeApi.my(), gradeApi.alerts()])
    summary.value = my.data
    alerts.value = warning.data.items
    threshold.value = warning.data.threshold
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <h2 style="margin: 0 0 6px; font-size: 20px">成绩与学情</h2>
      <p class="jw-muted" style="margin: 0">
        总评 = 平时 40% + 期末 60%，由教务系统统一计算。低于 {{ threshold }} 分会在下方标红提示。
      </p>
    </el-card>

    <el-row :gutter="12" style="margin-bottom: 12px">
      <el-col :xs="8" :sm="8">
        <el-card shadow="never"><el-statistic title="平均分" :value="summary?.avg_score ?? 0" :precision="1" /></el-card>
      </el-col>
      <el-col :xs="8" :sm="8">
        <el-card shadow="never"><el-statistic title="已出分学分" :value="summary?.total_credit ?? 0" :precision="1" /></el-card>
      </el-col>
      <el-col :xs="8" :sm="8">
        <el-card shadow="never">
          <el-statistic title="预警门数" :value="summary?.warning_count ?? 0" />
        </el-card>
      </el-col>
    </el-row>

    <el-alert v-if="alerts.length > 0" type="warning" :closable="false" show-icon style="margin-bottom: 12px">
      <template #title>有 {{ alerts.length }} 门课程低于 {{ threshold }} 分</template>
      <div class="jw-muted">
        <span v-for="a in alerts" :key="a.course_id" style="margin-right: 12px">
          {{ a.course_name }}：{{ a.final }} 分
        </span>
        建议尽快联系任课教师，确认补考或补交方案。
      </div>
    </el-alert>

    <el-card shadow="never">
      <template #header>成绩明细</template>
      <el-table :data="summary?.items ?? []" style="width: 100%">
        <el-table-column prop="name" label="课程" min-width="140" />
        <el-table-column prop="code" label="课程号" width="100" />
        <el-table-column prop="teacher_name" label="教师" width="100" />
        <el-table-column prop="credit" label="学分" width="70" />
        <el-table-column prop="usual" label="平时" width="80" />
        <el-table-column prop="exam" label="期末" width="80" />
        <el-table-column label="总评" width="100">
          <template #default="{ row }">
            <span :style="{ color: row.is_warning ? '#c45656' : undefined, fontWeight: 600 }">
              {{ row.final ?? '未出分' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag v-if="row.is_warning" type="danger" size="small">预警</el-tag>
            <el-tag v-else-if="row.final !== null" type="success" size="small">正常</el-tag>
            <el-tag v-else type="info" size="small">待录入</el-tag>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && (summary?.items.length ?? 0) === 0" description="还没有成绩记录" />
    </el-card>
  </div>
</template>