<template>
  <div class="similar-page">
    <t-card :bordered="false" class="filter-card">
      <t-space>
        <t-select
          v-model="code"
          :options="stockOptions"
          :loading="loadingBasic"
          filterable
          clearable
          placeholder="搜索/选择股票"
          style="width: 320px"
          @change="onCodeChange"
        />
        <t-radio-group v-model="window" variant="default-filled" @change="onWindowChange">
          <t-radio-button value="10">10天</t-radio-button>
          <t-radio-button value="20">20天</t-radio-button>
          <t-radio-button value="30">30天</t-radio-button>
          <t-radio-button value="60">60天</t-radio-button>
        </t-radio-group>
      </t-space>
    </t-card>

    <similar-kline v-if="code" :code="code" :window="Number(window)" :sample-size="50" />
    <t-card v-else :bordered="false">
      <t-icon name="info-circle" />
      请先选择一只股票
    </t-card>
  </div>
</template>
<script setup lang="ts">
import { onMounted, ref } from 'vue';

import { getStockBasicList } from '@/api/stock';
import SimilarKline from '@/components/SimilarKline.vue';

defineOptions({ name: 'StockSimilar' });

const code = ref('');
const window = ref('20');
const stockOptions = ref<{ label: string; value: string }[]>([]);
const loadingBasic = ref(false);

const onCodeChange = () => {
  /* 选择即触发 SimilarKline 的 watch(code) */
};
const onWindowChange = () => {
  /* 切换窗口即触发组件 watch(window) */
};

async function loadBasic() {
  loadingBasic.value = true;
  try {
    // 后端 /api/stock/basic/ 直接返回 StockBasicItem 列表 [{code,name,...}]
    const list = await getStockBasicList();
    stockOptions.value = list.map((s) => ({
      label: `${s.name} ${s.code}`,
      value: s.code,
    }));
  } catch (e) {
    console.error('load basic failed', e);
  } finally {
    loadingBasic.value = false;
  }
}

onMounted(loadBasic);
</script>
<style lang="less" scoped>
.similar-page {
  width: 100%;
}

.filter-card {
  margin-bottom: 12px;
}
</style>
