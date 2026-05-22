import 'nprogress/nprogress.css'; // progress bar style

import NProgress from 'nprogress'; // progress bar
import type { RouteRecordRaw } from 'vue-router';

import router from '@/router';
import { getPermissionStore } from '@/store';
import { PAGE_NOT_FOUND_ROUTE } from '@/utils/route/constant';

NProgress.configure({ showSpinner: false });

router.beforeEach(async (to, from, next) => {
  NProgress.start();

  const permissionStore = getPermissionStore();

  const { asyncRoutes } = permissionStore;

  if (asyncRoutes && asyncRoutes.length === 0) {
    const routeList = await permissionStore.buildAsyncRoutes();
    routeList.forEach((item: RouteRecordRaw) => {
      router.addRoute(item);
    });

    if (to.name === PAGE_NOT_FOUND_ROUTE.name) {
      // 动态添加路由后,此处应当重定向到fullPath,否则会加载404页面内容
      next({ path: to.fullPath, replace: true, query: to.query });
    } else {
      const redirect = decodeURIComponent((from.query.redirect || to.path) as string);
      next(to.path === redirect ? { ...to, replace: true } : { path: redirect, query: to.query });
      return;
    }
  }
  if (router.hasRoute(to.name)) {
    next();
  } else {
    next(`/`);
  }
  NProgress.done();
});

router.afterEach(() => {
  NProgress.done();
});
