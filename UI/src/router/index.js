import { createRouter, createWebHistory } from "vue-router";

const routes = [
  {
    path: "/",
    name: "Dashboard",
    component: () => import("@/views/Dashboard.vue"),
    meta: { title: "Dashboard" },
  },
  {
    path: "/components",
    name: "Components",
    component: () => import("@/views/Components.vue"),
    meta: { title: "Components" },
  },
  {
    path: "/components/:id",
    name: "ComponentDetail",
    component: () => import("@/views/ComponentDetail.vue"),
    props: true,
    meta: { title: "Component Detail" },
  },
  {
    path: "/categories",
    name: "Categories",
    component: () => import("@/views/Categories.vue"),
    meta: { title: "Categories" },
  },
  {
    path: "/boxes",
    name: "Boxes",
    component: () => import("@/views/Boxes.vue"),
    meta: { title: "Storage Boxes" },
  },
  {
    path: "/boxes/labels",
    name: "BoxLabelsPrint",
    component: () => import("@/views/BoxLabelsPrint.vue"),
    meta: { title: "Print Box Labels" },
  },
  {
    path: "/projects",
    name: "Projects",
    component: () => import("@/views/Projects.vue"),
    meta: { title: "Projects" },
  },
  {
    path: "/projects/:id",
    name: "ProjectDetail",
    component: () => import("@/views/ProjectDetail.vue"),
    meta: { title: "Project Detail" },
  },
  {
    path: "/vendors",
    name: "Vendors",
    component: () => import("@/views/Vendors.vue"),
    meta: { title: "Vendors" },
  },
  {
    path: "/orders",
    name: "Orders",
    component: () => import("@/views/Orders.vue"),
    meta: { title: "Purchase Orders" },
  },
  {
    path: "/purchaseorder",
    name: "PurchaseOrder",
    component: () => import("@/views/PurchaseOrder.vue"),
    meta: { title: "Create Purchase Order" },
  },
  {
    path: "/settings",
    name: "Settings",
    component: () => import("@/views/Settings.vue"),
    meta: { title: "Settings" },
  },
  {
    path: "/:pathMatch(.*)*",
    name: "NotFound",
    component: () => import("@/views/NotFound.vue"),
    meta: { title: "Not Found" },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) {
      return savedPosition;
    }
    return { top: 0 };
  },
});

router.afterEach((to) => {
  document.title = to.meta?.title ? `${to.meta.title} — Invento` : "Invento";
});

router.onError((err, to) => {
  if (/dynamically imported module|ChunkLoadError/i.test(err?.message || "")) {
    window.location.assign(to.fullPath);
  }
});

export default router;
