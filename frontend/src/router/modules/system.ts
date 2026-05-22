import { SettingIcon } from 'tdesign-icons-vue-next';
import { shallowRef } from 'vue';

import Layout from '@/layouts/index.vue';

export default [
  {
    path: '/system',
    component: Layout,
    redirect: '/system/backfill',
    name: 'system',
    meta: {
      title: {
        zh_CN: '系统设置',
        en_US: 'System Settings',
      },
      icon: shallowRef(SettingIcon),
      orderNo: 2,
    },
    children: [
      {
        path: 'backfill',
        name: 'systemBackfill',
        component: () => import('@/pages/system/backfill/index.vue'),
        meta: {
          title: {
            zh_CN: '历史数据回补',
            en_US: 'Data Backfill',
          },
        },
      },
      {
        path: 'calendar',
        name: 'systemCalendar',
        component: () => import('@/pages/system/calendar/index.vue'),
        meta: {
          title: {
            zh_CN: '交易日历',
            en_US: 'Trade Calendar',
          },
        },
      },
    ],
  },
];