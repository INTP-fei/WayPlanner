<script setup>
import {ref,onMounted} from 'vue'
import {useRoute} from 'vue-router'
import {PenLine} from 'lucide-vue-next'
import api,{imgError} from '../api'
const route=useRoute(),rows=ref([]),count=ref(0),page=ref(1),search=ref(''),busy=ref(false)
async function load(){busy.value=true;try{const data=await api.get('notes/',{params:{page:page.value,search:search.value,...route.query}});rows.value=data.results;count.value=data.count}catch{}finally{busy.value=false}}
onMounted(load)
</script>
<template><div class="page-head"><div><span class="eyebrow">Stories along the way</span><h1>把走过的风景，写成故事</h1><p class="muted">收藏别人的旅行灵感，也分享自己的晴天时刻。</p></div><router-link to="/notes/create" class="button"><PenLine :size="17"/>写一篇游记</router-link></div><div class="filters"><el-input v-model="search" placeholder="搜索游记或作者" clearable @keyup.enter="page=1;load()" @clear="page=1;load()"/><el-button @click="page=1;load()">搜索</el-button></div><div v-loading="busy" style="min-height:200px"><div class="grid"><article v-for="note in rows" :key="note.id" class="card spot-card"><router-link :to="`/notes/${note.id}`"><div class="cover"><img :src="note.cover_image||'/landscape.svg'" :alt="note.title" @error="imgError"/><span class="chip">{{note.visibility==='private'?'仅自己可见':'旅行手记'}}</span></div><div class="card-content"><h3>{{note.title}}</h3><p class="summary">{{note.content.replace(/[#*`]/g,'').slice(0,100)}}</p><div class="space-between"><small>{{note.author_name}}</small><small>♡ {{note.likes_count}} · 收藏 {{note.favorites_count}}</small></div></div></router-link></article></div><el-empty v-if="!busy&&!rows.length" description="这里还没有故事，来写下第一篇吧"/></div><div class="pagination"><el-pagination v-model:current-page="page" :total="count" :page-size="12" layout="prev,pager,next,total" @current-change="load"/></div></template>
