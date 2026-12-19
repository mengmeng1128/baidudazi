<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { focusApi, type AccessoryItem, type FocusStatus, type OutfitItem, type PetState } from '@/api/assistant'

const status = ref<FocusStatus | null>(null)
const loading = ref(false)
const busy = ref(false)

const stageMeta = [
  { key: 'egg', name: '蛋', threshold: 0, desc: '刚开始专注，蛋里孕育着你自己的节奏。' },
  { key: 'baby', name: '幼崽', threshold: 101, desc: '破壳而出，开始跟着你一起安静下来。' },
  { key: 'teen', name: '少年', threshold: 301, desc: '学会陪你复盘，专注的时候更沉稳。' },
  { key: 'adult', name: '成年', threshold: 701, desc: '完全体形态，见证长期坚持的结果。' },
]

const speciesOptions = [
  { id: 'dog', name: '小狗', desc: '活泼，陪你一起冲' },
  { id: 'cat', name: '小猫', desc: '安静，专注力满格' },
  { id: 'sheep', name: '绵羊', desc: '柔软，治愈系伙伴' },
]

// 萌宠立绘：3 个物种 × 6 个造型（基础 + 5 套衣服），webp 640×640 打包进前端
const PET_ART: Record<string, string> = {
  'dog-base': '/pet/dog-base.webp',
  'dog-hoodie': '/pet/dog-hoodie.webp',
  'dog-cape': '/pet/dog-cape.webp',
  'dog-hanfu': '/pet/dog-hanfu.webp',
  'dog-coat': '/pet/dog-coat.webp',
  'dog-party': '/pet/dog-party.webp',
  'cat-base': '/pet/cat-base.webp',
  'cat-hoodie': '/pet/cat-hoodie.webp',
  'cat-cape': '/pet/cat-cape.webp',
  'cat-hanfu': '/pet/cat-hanfu.webp',
  'cat-coat': '/pet/cat-coat.webp',
  'cat-party': '/pet/cat-party.webp',
  'lamb-base': '/pet/lamb-base.webp',
  'lamb-hoodie': '/pet/lamb-hoodie.webp',
  'lamb-cape': '/pet/lamb-cape.webp',
  'lamb-hanfu': '/pet/lamb-hanfu.webp',
  'lamb-coat': '/pet/lamb-coat.webp',
  'lamb-party': '/pet/lamb-party.webp',
}
const SPECIES_ART: Record<string, string> = { dog: 'dog', cat: 'cat', sheep: 'lamb' }

function artUrl(sp: string, look: string): string {
  return PET_ART[`${SPECIES_ART[sp] ?? 'dog'}-${look}`] ?? PET_ART['dog-base']
}

const pet = computed(() => status.value?.pet ?? null)
const species = computed(() => pet.value?.species ?? 'dog')
const outfit = computed(() => pet.value?.outfit ?? 'none')
const petImage = computed(() => artUrl(species.value, outfit.value === 'none' ? 'base' : outfit.value))

function thumbOf(look: string): string {
  return artUrl(species.value, look === 'none' ? 'base' : look)
}
const isEgg = computed(() => (pet.value?.stage ?? 'egg') === 'egg')
const outfits = computed<OutfitItem[]>(() => pet.value?.outfits ?? [])
const accMap = computed<Record<string, string>>(() => pet.value?.accessories ?? {})
const accItems = computed<AccessoryItem[]>(() => pet.value?.accessory_items ?? [])
const accGroups = computed(() =>
  ['hat', 'neck', 'ear', 'eye'].map((slot) => ({
    slot,
    name: accItems.value.find((a) => a.slot === slot)?.slot_name ?? slot,
    items: accItems.value.filter((a) => a.slot === slot),
  })),
)
const currentIndex = computed(() => stageMeta.findIndex((s) => s.key === pet.value?.stage))
const progress = computed(() => {
  if (!pet.value || pet.value.next_threshold === null) return 100
  return Math.min(100, Math.round((pet.value.exp / pet.value.next_threshold) * 100))
})
const todayMinutes = computed(() => Math.floor((status.value?.today.effective_seconds ?? 0) / 60))

function applyPet(next: Partial<PetState>) {
  if (!status.value) return
  status.value.pet = { ...status.value.pet, ...next }
}

async function load() {
  loading.value = true
  try {
    const res = await focusApi.status()
    status.value = res.data
  } catch {
    /* 拦截器已提示 */
  } finally {
    loading.value = false
  }
}

async function chooseSpecies(id: string) {
  if (busy.value || species.value === id) return
  busy.value = true
  try {
    const res = await focusApi.setSpecies(id)
    applyPet(res.data)
    ElMessage.success(`已换成${res.data.species_name}`)
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

async function wear(item: OutfitItem) {
  if (busy.value) return
  if (!item.unlocked) {
    ElMessage.info(`累计成长值到 ${item.exp_required} 点即可解锁「${item.name}」，再专注 ${item.exp_required - (pet.value?.exp ?? 0)} 点`)
    return
  }
  busy.value = true
  try {
    // 点已穿戴的再点一次 = 脱下
    const res = await focusApi.wearOutfit(item.wearing ? 'none' : item.id)
    applyPet(res.data)
    ElMessage.success(res.data.outfit === 'none' ? '已脱下' : `穿上了「${res.data.outfit_name}」`)
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

async function wearAcc(item: AccessoryItem) {
  if (busy.value) return
  if (!item.unlocked) {
    ElMessage.info(`累计成长值到 ${item.exp_required} 点解锁「${item.name}」，再专注 ${item.exp_required - (pet.value?.exp ?? 0)} 点`)
    return
  }
  busy.value = true
  try {
    const res = await focusApi.wearAccessory(item.slot, item.wearing ? 'none' : item.id)
    applyPet(res.data)
    ElMessage.success(item.wearing ? '已摘下' : `戴上了「${item.name}」`)
  } catch {
    /* 拦截器已提示 */
  } finally {
    busy.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="jw-page" v-loading="loading">
    <el-card shadow="never" style="margin-bottom: 12px">
      <h2 style="margin: 0 0 6px; font-size: 20px">我的萌宠</h2>
      <p class="jw-muted" style="margin: 0">
        每有效专注 1 分钟获得 1 点成长值。萌宠种类随时可换，衣服用累计成长值解锁，形态随专注时长一路长大。
      </p>
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <div class="hero">
        <div class="hero__art">
        <svg v-if="isEgg" class="hero__svg" :class="`hero__svg--${pet?.stage ?? 'egg'}`" viewBox="0 0 160 160" aria-hidden="true">
          <defs>
            <linearGradient id="wingGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#a8e6ff" />
              <stop offset="100%" stop-color="#7b9ff0" />
            </linearGradient>
            <linearGradient id="capeGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#8f6ce8" />
              <stop offset="100%" stop-color="#5b3fb0" />
            </linearGradient>
            <radialGradient id="furWarm" cx="0.36" cy="0.3" r="0.86">
              <stop offset="0%" stop-color="#ffe7c8" />
              <stop offset="100%" stop-color="#f0bd84" />
            </radialGradient>
            <radialGradient id="furCool" cx="0.36" cy="0.3" r="0.86">
              <stop offset="0%" stop-color="#eef4fb" />
              <stop offset="100%" stop-color="#c8d6e8" />
            </radialGradient>
            <radialGradient id="furWool" cx="0.36" cy="0.3" r="0.86">
              <stop offset="0%" stop-color="#ffffff" />
              <stop offset="100%" stop-color="#f0ebdf" />
            </radialGradient>
          </defs>

          <ellipse cx="80" cy="143" rx="42" ry="8" fill="#ece2d6" />

          <!-- 蛋阶段：藏在小蛋壳里 -->
          <template v-if="isEgg">
            <path d="M80 26 C104 26 120 62 120 92 C120 118 102 136 80 136 C58 136 40 118 40 92 C40 62 56 26 80 26 Z"
                  fill="#fdf1e7" stroke="#c96a3d" stroke-width="3.5" />
            <path d="M52 92 Q66 84 80 92 Q94 100 108 92" stroke="#e8c9b4" stroke-width="3" fill="none" />
            <path d="M48 112 Q68 104 90 112 Q104 118 114 112" stroke="#e8c9b4" stroke-width="3" fill="none" />
            <circle cx="66" cy="76" r="4" fill="#c96a3d" opacity="0.6" />
            <circle cx="96" cy="72" r="3" fill="#c96a3d" opacity="0.4" />
          </template>

          <template v-else>
            <!-- 物种本体 -->
            <g v-if="species === 'dog'">
              <ellipse cx="42" cy="104" rx="13" ry="24" fill="#e0a06a" stroke="#a4652f" stroke-width="2.5" transform="rotate(14 42 104)" />
              <ellipse cx="118" cy="104" rx="13" ry="24" fill="#e0a06a" stroke="#a4652f" stroke-width="2.5" transform="rotate(-14 118 104)" />
              <circle cx="80" cy="92" r="40" fill="url(#furWarm)" stroke="#a4652f" stroke-width="3.5" />
              <ellipse cx="80" cy="106" rx="17" ry="13" fill="#fdf1e7" />
              <ellipse cx="80" cy="99" rx="6.5" ry="4.5" fill="#4a3222" />
              <path d="M80 104 Q80 112 73 113" stroke="#4a3222" stroke-width="2.4" fill="none" stroke-linecap="round" />
              <path d="M80 104 Q80 112 87 113" stroke="#4a3222" stroke-width="2.4" fill="none" stroke-linecap="round" />
            </g>

            <g v-else-if="species === 'cat'">
              <polygon points="62,58 50,26 78,44" fill="#9db4d0" stroke="#4a5b75" stroke-width="3" />
              <polygon points="98,58 110,26 82,44" fill="#9db4d0" stroke="#4a5b75" stroke-width="3" />
              <circle cx="80" cy="92" r="40" fill="#d6e0ec" stroke="#4a5b75" stroke-width="3.5" />
              <ellipse cx="80" cy="104" rx="14" ry="10" fill="#ffffff" />
              <polygon points="80,100 75,105 85,105" fill="#e28b9b" />
              <path d="M80 105 Q80 110 74 111" stroke="#4a5b75" stroke-width="2.2" fill="none" stroke-linecap="round" />
              <path d="M80 105 Q80 110 86 111" stroke="#4a5b75" stroke-width="2.2" fill="none" stroke-linecap="round" />
              <g stroke="#8fa3bd" stroke-width="1.8" stroke-linecap="round">
                <path d="M38 96 L58 99" />
                <path d="M38 106 L58 104" />
                <path d="M122 96 L102 99" />
                <path d="M122 106 L102 104" />
              </g>
            </g>

            <g v-else>
              <circle cx="80" cy="92" r="40" fill="#f7f3ec" stroke="#b6a894" stroke-width="3" />
              <g fill="#ffffff" stroke="#c9bcaa" stroke-width="2">
                <circle cx="46" cy="70" r="13" />
                <circle cx="60" cy="56" r="14" />
                <circle cx="80" cy="50" r="15" />
                <circle cx="100" cy="56" r="14" />
                <circle cx="114" cy="70" r="13" />
                <circle cx="46" cy="98" r="12" />
                <circle cx="114" cy="98" r="12" />
              </g>
              <ellipse cx="80" cy="104" rx="15" ry="11" fill="#f2ddd0" />
              <ellipse cx="80" cy="100" rx="5" ry="3.6" fill="#6b4b3a" />
              <path d="M80 104 Q80 110 74 111" stroke="#6b4b3a" stroke-width="2.2" fill="none" stroke-linecap="round" />
              <path d="M80 104 Q80 110 86 111" stroke="#6b4b3a" stroke-width="2.2" fill="none" stroke-linecap="round" />
            </g>

            <!-- 眼睛（通用） -->
            <circle cx="68" cy="86" r="5.8" fill="#3b2f2a" />
            <circle cx="92" cy="86" r="5.8" fill="#3b2f2a" />
            <circle cx="70.2" cy="83.4" r="2.2" fill="#ffffff" />
            <circle cx="94.2" cy="83.4" r="2.2" fill="#ffffff" />
            <circle cx="66" cy="89.2" r="1.1" fill="#ffffff" opacity="0.75" />
            <circle cx="90" cy="89.2" r="1.1" fill="#ffffff" opacity="0.75" />
            <ellipse cx="57" cy="99" rx="6" ry="3.4" fill="#f0a0a0" opacity="0.4" />
            <ellipse cx="103" cy="99" rx="6" ry="3.4" fill="#f0a0a0" opacity="0.4" />

            <!-- 衣服层 -->
            <g v-if="outfit === 'wings'">
              <path d="M44 84 Q10 62 18 96 Q22 116 44 110 Z" fill="url(#wingGrad)" stroke="#5f86c9" stroke-width="2" />
              <path d="M116 84 Q150 62 142 96 Q138 116 116 110 Z" fill="url(#wingGrad)" stroke="#5f86c9" stroke-width="2" />
            </g>
            <g v-if="outfit === 'cape'">
              <path d="M56 118 Q80 108 104 118 L112 140 Q80 128 48 140 Z" fill="url(#capeGrad)" />
              <polygon points="80,116 82.6,122 89,122 84,126 86,132 80,128 74,132 76,126 71,122 77.4,122" fill="#ffe08a" />
            </g>
            <g v-if="outfit === 'gown'">
              <path d="M52 120 L108 120 L118 146 L42 146 Z" fill="#1f3b73" />
              <path d="M68 120 L80 136 L92 120 Z" fill="#ffffff" opacity="0.9" />
              <path d="M80 120 L80 146" stroke="#ffffff" stroke-width="1.6" opacity="0.5" />
            </g>
            <g v-if="outfit === 'sweater'">
              <path d="M50 118 Q80 108 110 118 L114 144 Q80 134 46 144 Z" fill="#d64c5a" />
              <g stroke="#ffffff" stroke-width="2.4" opacity="0.85">
                <path d="M50 126 Q80 118 110 126" fill="none" />
                <path d="M48 134 Q80 126 112 134" fill="none" />
              </g>
            </g>
            <g v-if="outfit === 'scarf'">
              <path d="M54 116 Q80 130 106 116 Q104 126 80 136 Q56 126 54 116 Z" fill="#e4572e" stroke="#b53f1f" stroke-width="1.6" />
              <path d="M100 124 L112 142 L104 145 L94 128 Z" fill="#e4572e" stroke="#b53f1f" stroke-width="1.6" />
            </g>
            <g v-if="outfit === 'space'">
              <circle cx="80" cy="92" r="50" fill="#bfe6ff" opacity="0.32" stroke="#3aa0d8" stroke-width="3" />
              <path d="M130 62 L138 50" stroke="#3aa0d8" stroke-width="3" stroke-linecap="round" />
              <circle cx="139" cy="47" r="4" fill="#ffb703" />
              <path d="M34 128 Q80 120 126 128" stroke="#3aa0d8" stroke-width="3" fill="none" opacity="0.7" />
            </g>
            <g v-if="outfit === 'halo'">
              <ellipse cx="80" cy="44" rx="26" ry="8" fill="none" stroke="#f2c94c" stroke-width="5" opacity="0.95" />
              <ellipse cx="80" cy="44" rx="26" ry="8" fill="none" stroke="#fff3c4" stroke-width="1.6" />
            </g>
            <g v-if="outfit === 'cap'">
              <path d="M44 56 Q80 26 116 56 L116 62 L44 62 Z" fill="#2c3e70" />
              <rect x="40" y="60" width="80" height="7" rx="3.5" fill="#1b2749" />
              <circle cx="80" cy="40" r="4.5" fill="#e8b23a" />
            </g>
            <g v-if="outfit === 'crown'">
              <polygon points="58,52 66,32 76,46 80,26 84,46 94,32 102,52" fill="#e8b23a" stroke="#b98a1c" stroke-width="2" />
              <circle cx="80" cy="42" r="3" fill="#e4572e" />
            </g>

            <!-- 配饰层：帽子 / 围巾 / 耳机 / 眼镜，四个槽位可同时戴 -->
            <g v-if="accMap.eye === 'round'">
              <circle cx="68" cy="86" r="12" fill="none" stroke="#3b2f2a" stroke-width="2.6" />
              <circle cx="92" cy="86" r="12" fill="none" stroke="#3b2f2a" stroke-width="2.6" />
              <path d="M80 86 L80 86" stroke="#3b2f2a" stroke-width="2.6" />
              <path d="M56 83 L51 78" stroke="#3b2f2a" stroke-width="2.6" stroke-linecap="round" />
              <path d="M104 83 L109 78" stroke="#3b2f2a" stroke-width="2.6" stroke-linecap="round" />
            </g>
            <g v-if="accMap.eye === 'sun'">
              <path d="M52 82 L78 82 Q80 96 66 96 Q52 96 52 82 Z" fill="#2f2f35" opacity="0.92" />
              <path d="M82 82 L108 82 Q108 96 94 96 Q80 96 82 82 Z" fill="#2f2f35" opacity="0.92" />
              <path d="M78 84 L82 84" stroke="#2f2f35" stroke-width="3" />
              <path d="M52 82 L44 76" stroke="#2f2f35" stroke-width="3" stroke-linecap="round" />
              <path d="M108 82 L116 76" stroke="#2f2f35" stroke-width="3" stroke-linecap="round" />
            </g>
            <g v-if="accMap.eye === 'star'">
              <path d="M64 78 l3.2 6.4 7 1 -5 5 1.2 7 -6.4 -3.4 -6.4 3.4 1.2 -7 -5 -5 7 -1 Z" fill="#ffd86b" stroke="#e0a83a" stroke-width="1.4" />
              <path d="M96 78 l3.2 6.4 7 1 -5 5 1.2 7 -6.4 -3.4 -6.4 3.4 1.2 -7 -5 -5 7 -1 Z" fill="#ffd86b" stroke="#e0a83a" stroke-width="1.4" />
            </g>
            <g v-if="accMap.ear === 'headphone'">
              <path d="M46 78 Q46 38 80 38 Q114 38 114 78" stroke="#43434d" stroke-width="7" fill="none" stroke-linecap="round" />
              <rect x="35" y="72" width="19" height="27" rx="9" fill="#43434d" />
              <rect x="106" y="72" width="19" height="27" rx="9" fill="#43434d" />
              <circle cx="44.5" cy="85" r="4" fill="#7ad0ff" opacity="0.9" />
              <circle cx="115.5" cy="85" r="4" fill="#7ad0ff" opacity="0.9" />
            </g>
            <g v-if="accMap.ear === 'buds'">
              <circle cx="48" cy="88" r="7" fill="#fbfbfd" stroke="#c9c9d1" stroke-width="2" />
              <circle cx="112" cy="88" r="7" fill="#fbfbfd" stroke="#c9c9d1" stroke-width="2" />
              <path d="M48 94 L48 103" stroke="#c9c9d1" stroke-width="3.4" stroke-linecap="round" />
              <path d="M112 94 L112 103" stroke="#c9c9d1" stroke-width="3.4" stroke-linecap="round" />
            </g>
            <g v-if="accMap.ear === 'armor'">
              <path d="M44 80 Q44 34 80 34 Q116 34 116 80" stroke="#7b5cd6" stroke-width="8" fill="none" stroke-linecap="round" />
              <rect x="32" y="70" width="22" height="30" rx="10" fill="#5b3fb0" />
              <rect x="106" y="70" width="22" height="30" rx="10" fill="#5b3fb0" />
              <path d="M40 84 L46 84" stroke="#a8e6ff" stroke-width="3.4" stroke-linecap="round" />
              <path d="M112 84 L118 84" stroke="#a8e6ff" stroke-width="3.4" stroke-linecap="round" />
            </g>
            <g v-if="accMap.neck === 'knit'">
              <path d="M56 114 Q80 128 104 114 Q100 126 80 132 Q60 126 56 114 Z" fill="#7fb3ff" stroke="#5a8fd8" stroke-width="2" />
              <path d="M98 124 L108 142 L100 145 L90 128 Z" fill="#7fb3ff" stroke="#5a8fd8" stroke-width="2" />
              <path d="M62 118 Q80 128 98 118" stroke="#a9cdfd" stroke-width="2" fill="none" />
            </g>
            <g v-if="accMap.neck === 'bow'">
              <path d="M72 120 L58 112 L58 128 Z" fill="#ff7a9c" />
              <path d="M88 120 L102 112 L102 128 Z" fill="#ff7a9c" />
              <circle cx="80" cy="120" r="5" fill="#e85b80" />
            </g>
            <g v-if="accMap.neck === 'bell'">
              <path d="M56 118 Q80 130 104 118" stroke="#e4572e" stroke-width="6" fill="none" stroke-linecap="round" />
              <circle cx="80" cy="128" r="6" fill="#f2c94c" stroke="#c9a02c" stroke-width="1.5" />
              <circle cx="78" cy="126" r="1.6" fill="#fff6cf" />
            </g>
            <g v-if="accMap.hat === 'beanie'">
              <path d="M46 62 Q80 22 114 62 L114 68 L46 68 Z" fill="#ff9eb5" stroke="#e5768e" stroke-width="2" />
              <rect x="44" y="64" width="72" height="9" rx="4.5" fill="#ffb8ca" />
              <circle cx="80" cy="24" r="6" fill="#ffe08a" />
            </g>
            <g v-if="accMap.hat === 'party'">
              <polygon points="80,8 97,60 63,60" fill="#8f6ce8" stroke="#6b4bb8" stroke-width="2" />
              <circle cx="80" cy="10" r="5" fill="#ffd86b" />
              <path d="M67 52 L93 52" stroke="#ffd86b" stroke-width="2" />
              <path d="M72 36 L88 36" stroke="#ffd86b" stroke-width="2" />
            </g>
            <g v-if="accMap.hat === 'beret'">
              <ellipse cx="80" cy="52" rx="34" ry="16" fill="#2f6f4f" />
              <path d="M48 56 Q80 40 112 56" stroke="#245a40" stroke-width="2" fill="none" />
              <circle cx="80" cy="33" r="4.5" fill="#245a40" />
            </g>
          </template>
        </svg>
        <img
          v-else
          class="hero__pet"
          :src="petImage"
          :alt="`${pet?.species_name ?? '小狗'}${outfit === 'none' ? '' : '·' + (pet?.outfit_name ?? '')}`"
        />
        <!-- 配饰叠加层：戴上的帽子/围巾/耳机/眼镜直接画在立绘上（viewBox 100×100 与立绘对齐） -->
        <svg v-if="!isEgg" class="hero__acc" viewBox="0 0 100 100" aria-hidden="true">
          <g v-if="accMap.hat === 'beanie'">
            <path d="M33 21 Q50 7 67 21 L67 25 L33 25 Z" fill="#ff9eb5" stroke="#e5768e" stroke-width="1.1" />
            <rect x="31" y="21" width="38" height="5" rx="2.5" fill="#ffb8ca" stroke="#e5768e" stroke-width="1" />
            <circle cx="50" cy="9" r="3.2" fill="#ffe08a" stroke="#e0b64f" stroke-width="0.8" />
          </g>
          <g v-else-if="accMap.hat === 'party'">
            <path d="M50 7 L63 25 L37 25 Z" fill="#8f6ce8" stroke="#6d4cc4" stroke-width="1.1" />
            <circle cx="50" cy="6" r="3.2" fill="#ffe08a" stroke="#e0b64f" stroke-width="0.8" />
            <path d="M43 19 L57 19" stroke="#ffe08a" stroke-width="1.4" />
          </g>
          <g v-else-if="accMap.hat === 'beret'">
            <ellipse cx="50" cy="19" rx="18" ry="7.5" fill="#d64c5a" stroke="#b03a47" stroke-width="1.1" />
            <circle cx="50" cy="11" r="2.8" fill="#ffd7d7" />
          </g>

          <g v-if="accMap.neck === 'knit'">
            <path d="M36 50 Q50 57 64 50 L64 56 Q50 63 36 56 Z" fill="#e4572e" stroke="#b93f1f" stroke-width="1" />
            <rect x="57" y="55" width="8" height="13" rx="2.5" fill="#e4572e" stroke="#b93f1f" stroke-width="1" />
            <path d="M57 60 L65 60 M57 64 L65 64" stroke="#ffd9c9" stroke-width="1" />
          </g>
          <g v-else-if="accMap.neck === 'bow'">
            <path d="M50 53 L41 47 L41 59 Z" fill="#ff8fb1" stroke="#e5768e" stroke-width="0.9" />
            <path d="M50 53 L59 47 L59 59 Z" fill="#ff8fb1" stroke="#e5768e" stroke-width="0.9" />
            <circle cx="50" cy="53" r="2.6" fill="#e5768e" />
          </g>
          <g v-else-if="accMap.neck === 'bell'">
            <rect x="38" y="50" width="24" height="4.5" rx="2.2" fill="#3aa0d8" stroke="#2a7ba8" stroke-width="0.9" />
            <circle cx="50" cy="58" r="4" fill="#f2c94c" stroke="#c9a02c" stroke-width="1" />
          </g>

          <g v-if="accMap.ear === 'headphone'">
            <path d="M30 33 Q30 17 50 17 Q70 17 70 33" stroke="#5b3fb0" stroke-width="2.6" fill="none" stroke-linecap="round" />
            <rect x="23" y="28" width="10" height="13" rx="4.5" fill="#7b5cd6" stroke="#5b3fb0" stroke-width="1" />
            <rect x="67" y="28" width="10" height="13" rx="4.5" fill="#7b5cd6" stroke="#5b3fb0" stroke-width="1" />
          </g>
          <g v-else-if="accMap.ear === 'buds'">
            <circle cx="29" cy="34" r="3.6" fill="#f7f7f7" stroke="#9aa4b2" stroke-width="1" />
            <circle cx="71" cy="34" r="3.6" fill="#f7f7f7" stroke="#9aa4b2" stroke-width="1" />
          </g>
          <g v-else-if="accMap.ear === 'armor'">
            <path d="M27 33 Q27 15 50 15 Q73 15 73 33" stroke="#2c3e70" stroke-width="3.2" fill="none" stroke-linecap="round" />
            <rect x="21" y="27" width="11" height="15" rx="4.5" fill="#3aa0d8" stroke="#2c3e70" stroke-width="1" />
            <rect x="68" y="27" width="11" height="15" rx="4.5" fill="#3aa0d8" stroke="#2c3e70" stroke-width="1" />
          </g>

          <g v-if="accMap.eye === 'round'">
            <circle cx="41" cy="34" r="6.2" fill="none" stroke="#5a4632" stroke-width="1.9" />
            <circle cx="59" cy="34" r="6.2" fill="none" stroke="#5a4632" stroke-width="1.9" />
            <path d="M47.2 34 L52.8 34" stroke="#5a4632" stroke-width="1.7" />
          </g>
          <g v-else-if="accMap.eye === 'sun'">
            <rect x="32" y="29" width="15" height="10" rx="4.5" fill="#2b2b2b" stroke="#111111" stroke-width="0.8" />
            <rect x="53" y="29" width="15" height="10" rx="4.5" fill="#2b2b2b" stroke="#111111" stroke-width="0.8" />
            <path d="M47 33.5 L53 33.5" stroke="#2b2b2b" stroke-width="2" />
          </g>
          <g v-else-if="accMap.eye === 'star'">
            <path d="M41 27.5 L43 32 L47.5 32 L44 35 L45 39.5 L41 36.5 L37 39.5 L38 35 L34.5 32 L39 32 Z" fill="#f2c94c" stroke="#c9a02c" stroke-width="0.9" />
            <path d="M59 27.5 L61 32 L65.5 32 L62 35 L63 39.5 L59 36.5 L55 39.5 L56 35 L52.5 32 L57 32 Z" fill="#f2c94c" stroke="#c9a02c" stroke-width="0.9" />
          </g>
        </svg>
        </div>

        <div class="hero__text">
          <h3 style="margin: 0">{{ pet?.nickname ?? '小专注' }}</h3>
          <p class="jw-muted" style="margin: 6px 0 10px">
            {{ pet?.species_name ?? '小狗' }} · {{ pet?.stage_name ?? '蛋' }} · {{ pet?.outfit_name ?? '不着装' }}
            · 累计 {{ pet?.exp ?? 0 }} 点
          </p>
          <el-progress :percentage="progress" :status="pet?.next_threshold === null ? 'success' : undefined" />
          <p class="jw-muted" style="margin: 8px 0 0; font-size: 13px">
            {{
              pet?.next_threshold === null
                ? '已到最终形态，继续保持专注'
                : `再获得 ${pet?.to_next} 点成长值进入「${stageMeta[currentIndex + 1]?.name ?? '下一阶段'}」`
            }}
          </p>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>
        选择你的萌宠
        <span class="jw-muted" style="font-weight: 400; font-size: 13px">（随时能换，不影响成长值和衣服）</span>
      </template>
      <div class="species">
        <button
          v-for="s in speciesOptions"
          :key="s.id"
          type="button"
          class="species__item"
          :class="{ 'is-active': species === s.id }"
          :disabled="busy"
          @click="chooseSpecies(s.id)"
        >
          <svg viewBox="0 0 48 48" width="40" height="40" aria-hidden="true">
            <template v-if="s.id === 'dog'">
              <ellipse cx="13" cy="30" rx="5" ry="9" fill="#e0a06a" stroke="#a4652f" stroke-width="2" transform="rotate(14 13 30)" />
              <ellipse cx="35" cy="30" rx="5" ry="9" fill="#e0a06a" stroke="#a4652f" stroke-width="2" transform="rotate(-14 35 30)" />
              <circle cx="24" cy="26" r="13" fill="#f3c58f" stroke="#a4652f" stroke-width="2.4" />
              <circle cx="20" cy="24" r="1.8" fill="#3b2f2a" />
              <circle cx="28" cy="24" r="1.8" fill="#3b2f2a" />
              <ellipse cx="24" cy="30" rx="3" ry="2.2" fill="#4a3222" />
            </template>
            <template v-else-if="s.id === 'cat'">
              <polygon points="14,16 10,5 21,12" fill="#9db4d0" stroke="#4a5b75" stroke-width="2" />
              <polygon points="34,16 38,5 27,12" fill="#9db4d0" stroke="#4a5b75" stroke-width="2" />
              <circle cx="24" cy="26" r="13" fill="#d6e0ec" stroke="#4a5b75" stroke-width="2.4" />
              <circle cx="20" cy="24" r="1.8" fill="#3b2f2a" />
              <circle cx="28" cy="24" r="1.8" fill="#3b2f2a" />
              <polygon points="24,29 21.5,32 26.5,32" fill="#e28b9b" />
            </template>
            <template v-else>
              <circle cx="24" cy="26" r="13" fill="#f7f3ec" stroke="#b6a894" stroke-width="2.4" />
              <g fill="#ffffff" stroke="#c9bcaa" stroke-width="1.6">
                <circle cx="13" cy="18" r="4.5" />
                <circle cx="19" cy="13" r="4.8" />
                <circle cx="26" cy="12" r="5" />
                <circle cx="32" cy="15" r="4.6" />
                <circle cx="36" cy="21" r="4" />
              </g>
              <circle cx="20" cy="26" r="1.8" fill="#3b2f2a" />
              <circle cx="28" cy="26" r="1.8" fill="#3b2f2a" />
              <ellipse cx="24" cy="31" rx="2.6" ry="1.8" fill="#6b4b3a" />
            </template>
          </svg>
          <strong>{{ s.name }}</strong>
          <span>{{ s.desc }}</span>
        </button>
      </div>
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>
        萌宠衣橱
        <span class="jw-muted" style="font-weight: 400; font-size: 13px">
          （累计成长值解锁，共 {{ outfits.length }} 件；再点一次已穿戴的即脱下）
        </span>
      </template>
      <div class="closet">
        <button
          v-for="o in outfits"
          :key="o.id"
          type="button"
          class="closet__item"
          :class="{ 'is-locked': !o.unlocked, 'is-wearing': o.wearing }"
          :disabled="busy"
          @click="wear(o)"
        >
          <img class="closet__dot" :src="thumbOf(o.id)" alt="" />
          <strong>{{ o.name }}</strong>
          <span class="closet__meta">
            {{ o.wearing ? '已穿戴' : o.unlocked ? '点击穿戴' : `需 ${o.exp_required} 点` }}
          </span>
        </button>
      </div>
    </el-card>

    <el-card shadow="never" style="margin-bottom: 12px">
      <template #header>
        配饰
        <span class="jw-muted" style="font-weight: 400; font-size: 13px">
          （帽子 / 围巾 / 耳机 / 眼镜 四个位置可同时戴，用累计成长值解锁）
        </span>
      </template>
      <div v-for="g in accGroups" :key="g.slot" class="acc-group">
        <p class="acc-group__title">{{ g.name }}</p>
        <div class="acc-row">
          <button
            v-for="a in g.items"
            :key="a.id"
            type="button"
            class="acc"
            :class="{ 'is-locked': !a.unlocked, 'is-on': a.wearing }"
            :disabled="busy"
            @click="wearAcc(a)"
          >
            <strong>{{ a.name }}</strong>
            <span>{{ a.wearing ? '已戴' : a.unlocked ? '点击戴' : `需 ${a.exp_required} 点` }}</span>
          </button>
        </div>
      </div>
    </el-card>

    <el-row :gutter="12" style="margin-bottom: 12px">
      <el-col :xs="12" :sm="6"><el-card shadow="never"><el-statistic title="今日专注" :value="todayMinutes" suffix="分" /></el-card></el-col>
      <el-col :xs="12" :sm="6"><el-card shadow="never"><el-statistic title="今日成长值" :value="status?.today.points_earned ?? 0" /></el-card></el-col>
      <el-col :xs="12" :sm="6"><el-card shadow="never"><el-statistic title="连续打卡" :value="status?.today.streak_days ?? 0" suffix="天" /></el-card></el-col>
      <el-col :xs="12" :sm="6"><el-card shadow="never"><el-statistic title="计分次数" :value="status?.today.session_count ?? 0" suffix="/8" /></el-card></el-col>
    </el-row>

    <el-card shadow="never">
      <template #header>成长阶段</template>
      <el-steps :active="currentIndex < 0 ? 0 : currentIndex" align-center finish-status="success">
        <el-step v-for="s in stageMeta" :key="s.key" :title="s.name" :description="`${s.threshold} 点起`" />
      </el-steps>
      <p class="jw-muted" style="margin: 12px 0 0">
        {{ currentIndex >= 0 ? stageMeta[currentIndex].desc : '完成一次有效专注即可开始成长。' }}
      </p>
      <el-divider />
      <el-descriptions :column="2" size="small" border>
        <el-descriptions-item label="今日打卡">{{ status?.today.is_checked_in ? '已打卡' : '未打卡' }}</el-descriptions-item>
        <el-descriptions-item label="今日封顶">{{ status?.today.cap_applied ? '已触发' : '未触发' }}</el-descriptions-item>
        <el-descriptions-item label="每日上限">{{ Math.floor((status?.today.daily_cap_seconds ?? 10800) / 60) }} 分钟</el-descriptions-item>
        <el-descriptions-item label="单次最小计分">60 秒</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<style scoped>
.hero {
  display: flex;
  gap: 20px;
  align-items: center;
}

.hero__svg {
  width: 132px;
  height: 132px;
  flex: 0 0 132px;
  transition: transform 0.4s ease;
}

.hero__svg--baby { transform: scale(0.92); }
.hero__svg--teen { transform: scale(1.02); }
.hero__svg--adult { transform: scale(1.1); }

.hero__text {
  flex: 1;
  min-width: 0;
}

.species {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.species__item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 12px 8px;
  border: 1.5px solid #e6ded3;
  border-radius: 12px;
  background: #fffdfa;
  cursor: pointer;
  transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}

.species__item strong {
  font-size: 14px;
}

.species__item span {
  font-size: 12px;
  color: #8a8178;
  text-align: center;
  line-height: 1.4;
}

.species__item.is-active {
  border-color: #c96a3d;
  box-shadow: 0 4px 14px rgba(201, 106, 61, 0.18);
  transform: translateY(-1px);
}

.species__item:disabled {
  opacity: 0.7;
  cursor: default;
}

.acc-group {
  margin-bottom: 10px;
}

.acc-group__title {
  margin: 0 0 6px;
  font-size: 13px;
  color: #8a8178;
}

.acc-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.acc {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
  border: 1.5px solid #e6ded3;
  border-radius: 10px;
  background: #fffdfa;
  cursor: pointer;
  text-align: left;
  font-size: 13px;
}

.acc span {
  margin-left: auto;
  font-size: 12px;
  color: #8a8178;
  white-space: nowrap;
}

.acc.is-locked {
  opacity: 0.55;
  background: #f7f4ef;
}

.acc.is-on {
  border-color: #c96a3d;
  background: #fff4ec;
}

.acc.is-on span {
  color: #c96a3d;
}

@media (min-width: 720px) {
  .acc-row { grid-template-columns: repeat(4, minmax(0, 1fr)); }
}

.closet {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.closet__item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border: 1.5px solid #e6ded3;
  border-radius: 10px;
  background: #fffdfa;
  cursor: pointer;
  text-align: left;
  transition: border-color 0.2s ease, background 0.2s ease;
}

.closet__item strong {
  font-size: 13px;
  white-space: nowrap;
}

.closet__meta {
  margin-left: auto;
  font-size: 12px;
  color: #8a8178;
  white-space: nowrap;
}

.closet__dot {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  flex: 0 0 14px;
}

.closet__item.is-locked {
  opacity: 0.55;
  background: #f7f4ef;
}

.closet__item.is-wearing {
  border-color: #c96a3d;
  background: #fff4ec;
}

.closet__item.is-wearing .closet__meta {
  color: #c96a3d;
}

@media (min-width: 720px) {
  .closet { grid-template-columns: repeat(4, minmax(0, 1fr)); }
}

@media (max-width: 480px) {
  .hero {
    flex-direction: column;
    text-align: center;
  }

  .species {
    grid-template-columns: 1fr;
  }
}
/* 立绘版萌宠：图文比例统一，衣橱缩略图按格子裁切 */
.hero__art {
  position: relative;
  width: 190px;
  height: 190px;
  flex: 0 0 190px;
}

.hero__pet {
  width: 100%;
  height: 100%;
  object-fit: contain;
  filter: drop-shadow(0 10px 18px rgba(120, 90, 60, 0.14));
}

.hero__acc {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.closet__dot {
  object-fit: cover;
  background: #f4eee7;
}
</style>