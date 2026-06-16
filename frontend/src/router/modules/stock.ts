import { ChartIcon } from 'tdesign-icons-vue-next';
import { shallowRef } from 'vue';

import Layout from '@/layouts/index.vue';

export default [
  {
    path: '/stock',
    component: Layout,
    redirect: '/stock/list',
    name: 'stock',
    meta: {
      title: {
        zh_CN: '股票数据',
        en_US: 'Stock Data',
      },
      icon: shallowRef(ChartIcon),
      orderNo: 1,
    },
    children: [
      {
        path: 'list',
        name: 'stockList',
        component: () => import('@/pages/stock/list/index.vue'),
        meta: {
          title: {
            zh_CN: '股票列表',
            en_US: 'Stock List',
          },
        },
      },
      {
        path: 'similar',
        name: 'stockSimilar',
        component: () => import('@/pages/stock/similar/index.vue'),
        meta: {
          title: {
            zh_CN: '相似K线',
            en_US: 'Similar K-line',
          },
        },
      },
      {
        path: 'detail/:code',
        name: 'stockDetail',
        component: () => import('@/pages/stock/detail/index.vue'),
        meta: {
          title: {
            zh_CN: '股票详情',
            en_US: 'Stock Detail',
          },
          hidden: true, // 从菜单中隐藏
        },
      },
    ],
  },
];
