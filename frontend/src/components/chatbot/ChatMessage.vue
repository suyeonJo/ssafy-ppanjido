<script setup>
defineProps({
  message: {
    type: Object,
    required: true,
  },
})
</script>

<template>
  <div
    :class="[
      'bubble',
      message.role,
    ]"
  >
    {{ message.text }}
  </div>
</template>