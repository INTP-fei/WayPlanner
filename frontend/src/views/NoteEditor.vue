<script setup>
import {reactive,ref,onMounted} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import {MdEditor,config} from 'md-editor-v3'
import DOMPurify from 'dompurify'
import Cropper from 'cropperjs'
import 'cropperjs/dist/cropper.css'
import 'md-editor-v3/lib/style.css'
import api,{upload,imgError} from '../api'
import {ElMessage} from 'element-plus'
const route=useRoute(),router=useRouter(),busy=ref(false),loading=ref(true),allowed=ref(true),spots=ref([]),trips=ref([])
config({editorExtensions:{cropper:{instance:Cropper},screenfull:{instance:{isEnabled:false}}}})
const form=reactive({title:'',content:'',cover_image:'',visibility:'public',spot:null,trip:null})
const tools=['bold','underline','italic','strikeThrough','title','sub','sup','quote','unorderedList','orderedList','task','codeRow','code','link','image','table','revoke','next','preview']
async function images(files,callback){try{const urls=[];for(const file of files)urls.push((await upload(file)).url);callback(urls)}catch{}}
async function cover(event){const file=event.target.files[0];if(!file)return;try{form.cover_image=(await upload(file)).url}catch{}}
async function searchSpots(query){try{spots.value=(await api.get('spots/',{params:{search:query}})).results}catch{}}
async function save(){if(!form.title.trim()||!form.content.trim())return ElMessage.warning('请填写标题和正文');busy.value=true;try{const result=route.params.id?await api.patch(`notes/${route.params.id}/`,form):await api.post('notes/',form);ElMessage.success('游记已保存');router.push(`/notes/${result.id}`)}catch{}finally{busy.value=false}}
onMounted(async()=>{try{trips.value=(await api.get('trips/',{params:{page_size:100}})).results;if(route.params.id){const note=await api.get(`notes/${route.params.id}/`);Object.keys(form).forEach(key=>form[key]=note[key]);if(note.spot){const spot=await api.get(`spots/${note.spot}/`);spots.value=[spot]}}}catch{allowed.value=false}finally{loading.value=false}})
</script>
<template><router-link to="/notes" class="back">返回游记社区</router-link><div v-loading="loading"><template v-if="allowed"><div class="page-head"><div><span class="eyebrow">Write your sunshine</span><h1>{{route.params.id?'编辑旅行故事':'写下你的旅行故事'}}</h1></div><el-button type="primary" size="large" :loading="busy" @click="save">保存游记</el-button></div><el-form label-position="top"><section class="card" style="margin-bottom:22px"><el-form-item label="游记标题" required><el-input v-model="form.title" maxlength="150" placeholder="给这段旅程起个名字"/></el-form-item><div class="form-grid"><el-form-item label="可见范围"><el-select v-model="form.visibility"><el-option value="public" label="公开分享"/><el-option value="private" label="仅自己可见"/></el-select></el-form-item><el-form-item label="封面图片"><input type="file" accept="image/jpeg,image/png,image/webp" @change="cover"/><img v-if="form.cover_image" class="cover-upload" :src="form.cover_image" @error="imgError"/></el-form-item><el-form-item label="关联景区（可选）"><el-select v-model="form.spot" clearable remote filterable :remote-method="searchSpots" placeholder="搜索景区"><el-option v-for="s in spots" :key="s.id" :label="s.name" :value="s.id"/></el-select></el-form-item><el-form-item label="关联我参与的路书（可选）"><el-select v-model="form.trip" clearable><el-option v-for="t in trips" :key="t.id" :value="t.id" :label="t.title"/></el-select></el-form-item></div></section><MdEditor v-model="form.content" :toolbars="tools" :no-highlight="true" :no-prettier="true" :no-echarts="true" :no-mermaid="true" :no-katex="true" :sanitize="html=>DOMPurify.sanitize(html)" @on-upload-img="images" style="height:600px"/></el-form></template><el-result v-else title="暂时无法编辑此游记" icon="warning"/></div></template>
