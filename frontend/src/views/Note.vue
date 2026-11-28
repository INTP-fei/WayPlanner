<script setup>
import {ref,computed,onMounted} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import DOMPurify from 'dompurify'
import {marked} from 'marked'
import api,{imgError} from '../api'
import {useAuth} from '../store'
import Comments from '../components/Comments.vue'
import {ElMessageBox} from 'element-plus'
const route=useRoute(),router=useRouter(),auth=useAuth(),note=ref(null),busy=ref(true)
const body=computed(()=>DOMPurify.sanitize(marked.parse(note.value?.content||''),{FORBID_TAGS:['style','iframe','form'],FORBID_ATTR:['style']}))
const canEdit=computed(()=>auth.user&&(auth.user.id===note.value?.author||auth.user.role==='admin'))
async function toggle(action){if(!auth.user)return router.push('/login');try{note.value=await api.post(`notes/${note.value.id}/${action}/`)}catch{}}
async function remove(){try{await ElMessageBox.confirm('确认删除这篇游记及其评论？','删除游记');await api.delete(`notes/${note.value.id}/`);router.push('/notes')}catch{}}
onMounted(async()=>{try{note.value=await api.get(`notes/${route.params.id}/`)}catch{}finally{busy.value=false}})
</script>
<template><router-link to="/notes" class="back">返回游记社区</router-link><div v-loading="busy"><div v-if="note" class="two-col"><section class="card"><img class="detail-cover" :src="note.cover_image||'/landscape.svg'" :alt="note.title" @error="imgError"/><span class="chip">{{note.visibility==='private'?'仅自己可见':'旅行故事'}}</span><h1 style="margin-top:18px">{{note.title}}</h1><p class="muted">{{note.author_name}} · {{new Date(note.created_at).toLocaleDateString()}}</p><div class="note-body" v-html="body"/><div class="actions" style="margin-top:30px"><el-button :type="note.is_liked?'danger':'default'" @click="toggle('like')">♡ {{note.is_liked?'已点赞':'点赞'}} {{note.likes_count}}</el-button><el-button :type="note.is_favorited?'warning':'default'" @click="toggle('favorite')">{{note.is_favorited?'已收藏':'收藏'}} {{note.favorites_count}}</el-button><router-link v-if="canEdit" :to="`/notes/${note.id}/edit`" class="button secondary">编辑游记</router-link><el-button v-if="canEdit" text type="danger" @click="remove">删除</el-button></div><div class="tag-row"><router-link v-if="note.spot" :to="`/spots/${note.spot}`" class="tag">查看关联景区</router-link><router-link v-if="note.trip" :to="`/trips/${note.trip}`" class="tag">查看关联路书（需要访问权限）</router-link></div></section><Comments target="note" :id="note.id" :can-moderate="auth.user?.id===note.author"/></div><el-result v-else-if="!busy" icon="warning" title="游记不存在或无权访问"><template #extra><router-link class="button" to="/notes">返回社区</router-link></template></el-result></div></template>
