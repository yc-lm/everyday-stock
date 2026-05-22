<template>
  <t-card :bordered="false" class="stat-card">
    <div class="stat-card-content">
      <div class="stat-card-title">{{ title }}</div>
      <div class="stat-card-value">
        <span class="value">{{ value }}</span>
        <span v-if="suffix" class="suffix">{{ suffix }}</span>
      </div>
      <div v-if="trend !== undefined" class="stat-card-trend">
        <trend :type="trend >= 0 ? 'up' : 'down'" :describe="trendText" />
      </div>
    </div>
  </t-card>
</template>

<script setup lang="ts">
import { computed } from 'vue';

import Trend from '@/components/trend/index.vue';
import { formatNumber } from '@/utils/format';

const props = defineProps({
  title: {
    type: String,
    required: true,
  },
  value: {
    type: [String, Number],
    required: true,
  },
  suffix: {
    type: String,
    default: '',
  },
  trend: {
    type: Number,
    default: undefined,
  },
});

const trendText = computed(() => {
  if (props.trend === undefined || props.trend === null) return '';
  const prefix = props.trend >= 0 ? '+' : '';
  return `${prefix}${formatNumber(props.trend, 2)}%`;
});
</script>

<style lang="less" scoped>
.stat-card {
  padding: var(--td-comp-paddingTB-xl) var(--td-comp-paddingLR-xxl);

  :deep(.t-card__body) {
    padding: 0;
  }

  .stat-card-content {
    display: flex;
    flex-direction: column;
    gap: var(--td-comp-margin-s);
  }

  .stat-card-title {
    font: var(--td-font-body-medium);
    color: var(--td-text-color-secondary);
  }

  .stat-card-value {
    display: flex;
    align-items: baseline;
    gap: var(--td-comp-margin-xs);

    .value {
      font-size: var(--td-font-size-headline-medium);
      line-height: var(--td-line-height-headline-medium);
      color: var(--td-text-color-primary);
      font-weight: 600;
    }

    .suffix {
      font: var(--td-font-body-small);
      color: var(--td-text-color-secondary);
    }
  }

  .stat-card-trend {
    margin-top: var(--td-comp-margin-s);
  }
}
</style>