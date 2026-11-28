<script setup>
import { Heart,MapPin,Star } from 'lucide-vue-next'
import { imgError } from '../api'
import XiaohongshuDetails from './XiaohongshuDetails.vue'
defineProps({spot:Object});defineEmits(['favorite'])
</script>
<template><article class="card spot-card"><router-link :to="`/spots/${spot.id}`"><div class="cover"><img :src="spot.cover_image||'/landscape.svg'" :alt="spot.name" @error="imgError"/><span class="chip">{{spot.level}} · {{spot.province}}</span><span class="rating">★ {{Number(spot.rating).toFixed(1)}}</span></div></router-link><div class="card-content"><small><MapPin :size="12"/> {{spot.province}} · {{spot.city}}</small><router-link :to="`/spots/${spot.id}`"><h3>{{spot.name}}</h3></router-link><div class="tag-row"><span v-for="tag in spot.tags.split(',').filter(Boolean)" :key="tag" class="tag">{{tag}}</span></div><div class="space-between"><span class="price">{{Number(spot.reference_price)===0?'免费':'¥'+Number(spot.reference_price)}} <small v-if="Number(spot.reference_price)">参考票价</small></span><el-button round :type="spot.is_favorited?'danger':'default'" @click="$emit('favorite',spot)"><Heart :size="15" :fill="spot.is_favorited?'currentColor':'none'"/> &nbsp;收藏</el-button></div><XiaohongshuDetails :spot="spot" compact/></div></article></template>
