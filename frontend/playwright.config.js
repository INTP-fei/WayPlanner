import {defineConfig} from '@playwright/test'
export default defineConfig({testDir:'./tests',timeout:180000,expect:{timeout:20000},workers:1,retries:0,reporter:'list',use:{baseURL:'http://127.0.0.1:5173',channel:'msedge',headless:true,viewport:{width:1440,height:1000},screenshot:'only-on-failure'},outputDir:'../tmp/browser-tests'})
