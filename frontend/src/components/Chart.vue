<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts/core'
import { BarChart, PieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
echarts.use([BarChart, PieChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer])
const props=defineProps({data:{type:Array,default:()=>[]},type:{default:'bar'}})
const root=ref(); let chart, observer
function render(){if(!chart)return;chart.setOption({color:['#78BCEB','#FFD978','#B9E6D3','#A9D8F3','#e7a2ae'],tooltip:{trigger:props.type==='bar'?'axis':'item'},grid:{left:40,right:15,top:20,bottom:38},...(props.type==='bar'?{xAxis:{type:'category',data:props.data.map(x=>x.name),axisLabel:{color:'#8297A8',fontSize:11}},yAxis:{type:'value',splitLine:{lineStyle:{color:'#edf4f9'}}}}:{}),series:[props.type==='bar'?{type:'bar',barMaxWidth:30,itemStyle:{borderRadius:[6,6,0,0]},data:props.data.map(x=>Number(x.value))}:{type:'pie',radius:['45%','72%'],data:props.data.map(x=>({name:x.name,value:Number(x.value)})),label:{fontSize:11}}]},true)}
watch(()=>props.data,render,{deep:true})
onMounted(()=>{chart=echarts.init(root.value);render();observer=new ResizeObserver(()=>chart?.resize());observer.observe(root.value)})
onUnmounted(()=>{observer?.disconnect();chart?.dispose();chart=null})
</script>
<template><div><div v-show="data.length" ref="root" class="chart"/><el-empty v-if="!data.length" description="还没有数据，去开启一段旅行吧" :image-size="70"/></div></template>
