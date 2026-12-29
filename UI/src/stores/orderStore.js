// src/stores/orderStore.js

import { defineStore } from "pinia";
import { ref } from "vue";
import orderService from "@/api/services/orderService";

export const useOrderStore = defineStore("order", () => {
  const orders = ref([]);
  const totalItems = ref(0);
  const currentOrder = ref(null);
  const loading = ref(false);
  const error = ref(null);
  const meta = ref({
    total_orders: 0,
    pending_orders: 0,
    delivered_orders: 0,
    total_spent: 0,
  });

  const fetchOrders = async (filters = {}) => {
    loading.value = true;
    error.value = null;
    try {
      const response = await orderService.getOrders(filters);
      orders.value = Array.isArray(response) ? response : response?.items || [];
      totalItems.value = Array.isArray(response)
        ? response.length
        : response?.total ?? orders.value.length;
    } catch (err) {
      error.value = err.message;
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const fetchOrdersMeta = async () => {
    try {
      const response = await orderService.getOrdersMeta();
      const m = Array.isArray(response) ? response[0] || {} : response || {};
      meta.value = {
        total_orders: Number(m.total_orders ?? 0),
        pending_orders: Number(m.pending_orders ?? 0),
        delivered_orders: Number(m.delivered_orders ?? 0),
        total_spent: Number(m.total_spent ?? 0),
      };
    } catch (err) {
      error.value = err.message;
      throw err;
    }
  };

  const fetchOrder = async (order_id) => {
    loading.value = true;
    error.value = null;
    try {
      currentOrder.value = await orderService.getOrderById(order_id);
      return currentOrder.value;
    } catch (err) {
      error.value = err.message;
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const createOrder = async (orderData) => {
    loading.value = true;
    error.value = null;
    try {
      const res = await orderService.createOrder(orderData);
      orders.value.unshift(res);
      return res;
    } catch (err) {
      error.value = err.message;
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const updateOrder = async (order_id, data) => {
    loading.value = true;
    error.value = null;
    try {
      const res = await orderService.updateOrder(order_id, data);
      const idx = orders.value.findIndex((o) => o.order_id === order_id);
      if (idx !== -1) orders.value[idx] = { ...orders.value[idx], ...res };
      if (currentOrder.value?.order_id === order_id) currentOrder.value = res;
      return res;
    } catch (err) {
      error.value = err.message;
      throw err;
    } finally {
      loading.value = false;
    }
  };

  const deleteOrder = async (order_id) => {
    loading.value = true;
    error.value = null;
    try {
      await orderService.deleteOrder(order_id);
      orders.value = orders.value.filter((o) => o.order_id !== order_id);
    } catch (err) {
      error.value = err.message;
      throw err;
    } finally {
      loading.value = false;
    }
  };

  return {
    orders,
    totalItems,
    currentOrder,
    loading,
    error,
    meta,
    fetchOrders,
    fetchOrdersMeta,
    fetchOrder,
    createOrder,
    updateOrder,
    deleteOrder,
  };
});
