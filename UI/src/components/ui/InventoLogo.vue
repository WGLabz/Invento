<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    aria-hidden="true"
  >
    <path d="M12 2.25L20.5 7.15L12 12.05L3.5 7.15L12 2.25Z" fill="currentColor" />
    <path
      d="M3.5 7.15V16.85L12 21.75L20.5 16.85V7.15"
      stroke="currentColor"
      stroke-width="2"
      stroke-linejoin="round"
      stroke-linecap="round"
    />
    <path d="M12 12.05V21.75" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
    <path d="M6.2 11.9L9.3 13.7" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
  </svg>
</template>

<script setup>
defineProps({
  size: {
    type: [Number, String],
    default: 24,
  },
})
</script>
