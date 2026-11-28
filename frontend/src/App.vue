<script setup>
import { onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Sun, Bell, Compass, Map, BookOpen, LogOut, UserRound, ShieldCheck } from 'lucide-vue-next'
import { useAuth } from './store'
const auth = useAuth(), route = useRoute(), router = useRouter()
async function logout() {try {await auth.logout()} finally {router.push('/login')}}
function expire() {auth.clear(); if (route.path !== '/login') router.push({path:'/login',query:{redirect:route.fullPath}})}
onMounted(() => window.addEventListener('session-expired', expire))
onUnmounted(() => window.removeEventListener('session-expired', expire))
</script>
<template>
  <header class="topbar"><div class="nav-wrap">
    <router-link to="/" class="brand"><span class="brand-icon"><Sun :size="25"/></span><span><strong>WayPlanner <small>晴空文旅</small></strong><em>智能攻略解析 · 多人协同路书</em></span></router-link>
    <nav class="nav-pills"><router-link to="/" :class="{active:route.path==='/' || route.path.startsWith('/spots')}"><Compass :size="16"/>探索景区</router-link><router-link to="/trips" :class="{active:route.path.startsWith('/trips')}"><Map :size="16"/>协同路书</router-link><router-link to="/notes" :class="{active:route.path.startsWith('/notes')}"><BookOpen :size="16"/>游记社区</router-link></nav>
    <div class="nav-user" v-if="auth.user"><router-link to="/profile" aria-label="消息通知"><el-badge :value="auth.unread" :hidden="!auth.unread"><Bell :size="20"/></el-badge></router-link><el-dropdown trigger="click"><button class="user-pill"><span class="avatar">{{auth.user.username.slice(0,1)}}</span>{{auth.user.username}}</button><template #dropdown><el-dropdown-menu><el-dropdown-item @click="router.push('/profile')"><UserRound :size="15"/>个人中心</el-dropdown-item><el-dropdown-item v-if="auth.user.role==='admin'" @click="router.push('/admin')"><ShieldCheck :size="15"/>管理员后台</el-dropdown-item><el-dropdown-item divided @click="logout"><LogOut :size="15"/>退出登录</el-dropdown-item></el-dropdown-menu></template></el-dropdown></div>
    <router-link v-else to="/login" class="button">登录 / 注册</router-link>
  </div></header>
  <main class="container"><router-view :key="route.fullPath"/></main>
  <footer>☀ WayPlanner 晴空文旅 <span>把旅行的期待，写进每一天。</span><small>课程作品 · 景区信息与预算仅供行程规划参考</small></footer>
</template>
