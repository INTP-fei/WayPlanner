<script setup>
import { computed, ref, watch } from 'vue'
import { ExternalLink, Search } from 'lucide-vue-next'
import { guideKeyword, xiaohongshuUrl } from '../travelLinks'

const props = defineProps({ spot: { type: Object, required: true }, compact: Boolean })
const topic = ref('旅游攻略')
const keyword = ref('')
const topics = ['旅游攻略', '景点介绍', '门票预约', '交通路线', '避坑指南']
watch(() => [props.spot.city, props.spot.name, topic.value], () => {
  keyword.value = guideKeyword(props.spot, topic.value)
}, { immediate: true })
const url = computed(() => xiaohongshuUrl(props.compact ? guideKeyword(props.spot) : keyword.value.trim()))
</script>

<template>
  <a v-if="compact" class="xhs-quick-link" :href="url" target="_blank" rel="noopener noreferrer">
    <ExternalLink :size="15" /> 景区详情 · 小红书网页版
  </a>
  <section v-else class="xhs-details">
    <span class="eyebrow">Xiaohongshu · 景区详情与攻略</span>
    <h2>去小红书，看看这里怎么玩</h2>
    <p class="muted">已为你填好景区关键词。打开小红书网页版，使用自己的小红书账号查看图文介绍、旅行体验和实用攻略。</p>
    <div class="xhs-topics" aria-label="攻略主题">
      <button v-for="item in topics" :key="item" type="button" :class="{ selected: topic === item }" :aria-pressed="topic === item" @click="topic = item">{{ item }}</button>
    </div>
    <el-input v-model="keyword" aria-label="小红书搜索关键词" placeholder="输入城市、景区及想了解的内容" maxlength="200">
      <template #prefix><Search :size="17" /></template>
    </el-input>
    <a class="button xhs-open" :href="url" target="_blank" rel="noopener noreferrer"><ExternalLink :size="18" /> 打开小红书网页版查看详情</a>
    <small>在新标签页打开，沿用该浏览器的小红书登录态；未登录时请在小红书页面登录。本站不读取账号、密码或登录凭证，详情内容在小红书展示。</small>
  </section>
</template>

<style scoped>
.xhs-details{border-top:1px solid #e6f0f6;margin-top:28px;padding-top:26px}
.xhs-details h2{margin:12px 0}
.xhs-topics{display:flex;flex-wrap:wrap;gap:9px;margin:18px 0}
.xhs-topics button{padding:9px 13px;border-radius:20px;background:#f2f9fe;border:1px solid #dcecf6;color:#547b95;font-size:14px}
.xhs-topics button.selected{background:#fff2ef;border-color:#f8c7bd;color:#b33a30}
.xhs-open{margin:16px 0;background:#e94c55;white-space:normal;text-align:center}
.xhs-details small{display:block;font-size:12px;line-height:1.8}
.xhs-quick-link{display:flex;gap:7px;align-items:center;justify-content:center;border:1px solid #f6d2d2;background:#fff5f4;color:#b33a30;border-radius:11px;padding:11px;margin-top:16px;font-size:13px}
.xhs-quick-link:hover{background:#ffeae6}
</style>
