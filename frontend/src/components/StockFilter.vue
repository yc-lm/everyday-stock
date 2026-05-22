<template>
  <t-card :bordered="false" class="stock-filter">
    <t-row :gutter="16">
      <!-- Common filters -->
      <t-col :span="3">
        <t-date-picker
          v-model="filters.date"
          :placeholder="datePlaceholder"
          clearable
          style="width: 100%"
          @change="handleFilterChange"
        />
      </t-col>
      <t-col :span="3">
        <t-input
          v-model="filters.code"
          :placeholder="codePlaceholder"
          clearable
          @change="handleFilterChange"
        />
      </t-col>
      <t-col :span="3">
        <t-input
          v-model="filters.name"
          :placeholder="namePlaceholder"
          clearable
          @change="handleFilterChange"
        />
      </t-col>
      <t-col :span="3">
        <t-select
          v-model="filters.orderBy"
          :placeholder="orderPlaceholder"
          clearable
          style="width: 100%"
          @change="handleFilterChange"
        >
          <t-option value="change_rate" label="涨跌幅" />
          <t-option value="volume" label="成交量" />
          <t-option value="turnover" label="成交额" />
          <t-option value="amplitude" label="振幅" />
          <t-option value="turnoverrate" label="换手率" />
        </t-select>
      </t-col>
      <t-col :span="2">
        <t-select
          v-model="filters.order"
          :placeholder="orderDirectionPlaceholder"
          clearable
          style="width: 100%"
          @change="handleFilterChange"
        >
          <t-option value="desc" label="降序" />
          <t-option value="asc" label="升序" />
        </t-select>
      </t-col>
      <t-col :span="2">
        <t-button theme="primary" @click="handleSearch">查询</t-button>
        <t-button theme="default" @click="handleReset">重置</t-button>
      </t-col>
    </t-row>

    <!-- Advanced filters -->
    <t-collapse class="advanced-filter">
      <t-collapse-panel header="高级筛选">
        <t-row :gutter="16">
          <t-col :span="4">
            <div class="filter-label">涨跌幅范围 (%)</div>
            <t-row :gutter="8">
              <t-col :span="6">
                <t-input-number
                  v-model="filters.changeRateMin"
                  :placeholder="minPlaceholder"
                  @change="handleFilterChange"
                />
              </t-col>
              <t-col :span="6">
                <t-input-number
                  v-model="filters.changeRateMax"
                  :placeholder="maxPlaceholder"
                  @change="handleFilterChange"
                />
              </t-col>
            </t-row>
          </t-col>
          <t-col :span="4">
            <div class="filter-label">成交量范围</div>
            <t-row :gutter="8">
              <t-col :span="6">
                <t-input-number
                  v-model="filters.volumeMin"
                  :placeholder="minPlaceholder"
                  @change="handleFilterChange"
                />
              </t-col>
              <t-col :span="6">
                <t-input-number
                  v-model="filters.volumeMax"
                  :placeholder="maxPlaceholder"
                  @change="handleFilterChange"
                />
              </t-col>
            </t-row>
          </t-col>
          <t-col :span="3">
            <div class="filter-label">行业</div>
            <t-select
              v-model="filters.industry"
              :placeholder="selectPlaceholder"
              clearable
              style="width: 100%"
              @change="handleFilterChange"
            >
              <t-option v-for="item in industries" :key="item" :value="item" :label="item" />
            </t-select>
          </t-col>
          <t-col :span="3">
            <div class="filter-label">市场</div>
            <t-select
              v-model="filters.market"
              :placeholder="selectPlaceholder"
              clearable
              style="width: 100%"
              @change="handleFilterChange"
            >
              <t-option v-for="item in markets" :key="item" :value="item" :label="item" />
            </t-select>
          </t-col>
          <t-col :span="4">
            <div class="filter-label">振幅范围 (%)</div>
            <t-row :gutter="8">
              <t-col :span="6">
                <t-input-number
                  v-model="filters.amplitudeMin"
                  :placeholder="minPlaceholder"
                  @change="handleFilterChange"
                />
              </t-col>
              <t-col :span="6">
                <t-input-number
                  v-model="filters.amplitudeMax"
                  :placeholder="maxPlaceholder"
                  @change="handleFilterChange"
                />
              </t-col>
            </t-row>
          </t-col>
          <t-col :span="4">
            <div class="filter-label">换手率范围 (%)</div>
            <t-row :gutter="8">
              <t-col :span="6">
                <t-input-number
                  v-model="filters.turnoverrateMin"
                  :placeholder="minPlaceholder"
                  @change="handleFilterChange"
                />
              </t-col>
              <t-col :span="6">
                <t-input-number
                  v-model="filters.turnoverrateMax"
                  :placeholder="maxPlaceholder"
                  @change="handleFilterChange"
                />
              </t-col>
            </t-row>
          </t-col>
        </t-row>
      </t-collapse-panel>
    </t-collapse>
  </t-card>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';

import { getStockBasic, type StockBasicResponse } from '@/api/stock';

const datePlaceholder = '选择日期';
const codePlaceholder = '股票代码';
const namePlaceholder = '股票名称';
const orderPlaceholder = '排序字段';
const orderDirectionPlaceholder = '排序方向';
const minPlaceholder = '最小';
const maxPlaceholder = '最大';
const selectPlaceholder = '请选择';

const emit = defineEmits(['search', 'reset', 'filterChange']);

const filters = ref({
  date: new Date().toISOString().split('T')[0],
  code: '',
  name: '',
  orderBy: '',
  order: '',
  changeRateMin: undefined as number | undefined,
  changeRateMax: undefined as number | undefined,
  volumeMin: undefined as number | undefined,
  volumeMax: undefined as number | undefined,
  industry: '',
  market: '',
  amplitudeMin: undefined as number | undefined,
  amplitudeMax: undefined as number | undefined,
  turnoverrateMin: undefined as number | undefined,
  turnoverrateMax: undefined as number | undefined,
});

const industries = ref<string[]>([]);
const markets = ref<string[]>([]);

const handleFilterChange = () => {
  emit('filterChange', filters.value);
};

const handleSearch = () => {
  emit('search', filters.value);
};

const handleReset = () => {
  filters.value = {
    date: new Date().toISOString().split('T')[0],
    code: '',
    name: '',
    orderBy: '',
    order: '',
    changeRateMin: undefined,
    changeRateMax: undefined,
    volumeMin: undefined,
    volumeMax: undefined,
    industry: '',
    market: '',
    amplitudeMin: undefined,
    amplitudeMax: undefined,
    turnoverrateMin: undefined,
    turnoverrateMax: undefined,
  };
  emit('reset');
};

onMounted(async () => {
  try {
    const response = await getStockBasic();
    industries.value = response.industries || [];
    markets.value = response.markets || [];
  } catch (error) {
    console.error('Failed to load basic data:', error);
  }
});
</script>

<style lang="less" scoped>
.stock-filter {
  padding: var(--td-comp-paddingTB-xl) var(--td-comp-paddingLR-xxl);
  margin-bottom: var(--td-comp-margin-xxl);

  :deep(.t-card__body) {
    padding: 0;
  }

  .advanced-filter {
    margin-top: var(--td-comp-margin-xl);
  }

  .filter-label {
    font: var(--td-font-body-small);
    color: var(--td-text-color-secondary);
    margin-bottom: var(--td-comp-margin-s);
  }
}
</style>