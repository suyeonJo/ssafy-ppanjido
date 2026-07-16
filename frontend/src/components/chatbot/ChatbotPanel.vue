<script setup>
import {
  computed,
  nextTick,
  ref,
  watch,
} from "vue";

import ChatMessage from "./ChatMessage.vue";
import { useChatbot } from "../../composables/useChatbot";

const props = defineProps({
  district: {
    type: String,
    default: "전체",
  },

  bakeryType: {
    type: String,
    default: "전체",
  },
});

const emit = defineEmits([
  "close",
  "recommend-places",
  "reset-recommendations",
]);

const messagesElement = ref(null);

const requestDistrict = computed(() => {
  return props.district === "전체"
    ? null
    : props.district;
});

const requestBakeryType = computed(() => {
  return props.bakeryType === "전체"
    ? null
    : props.bakeryType;
});

const hasActiveFilter = computed(() => {
  return Boolean(
    requestDistrict.value ||
      requestBakeryType.value,
  );
});

const activeFilterText = computed(() => {
  const district =
    requestDistrict.value || "전체 지역";

  const bakeryType =
    requestBakeryType.value || "전체 종류";

  return `${district} · ${bakeryType}`;
});

const {
  chatInput,
  chatLoading,
  chatError,
  messages,
  sendChat,
  resetChat,
} = useChatbot({
  onPlacesReceived(places) {
    emit("recommend-places", places);
  },

  onReset() {
    emit("reset-recommendations");
  },
});

async function handleSubmit() {
  await sendChat({
    district: requestDistrict.value,
    bakeryType: requestBakeryType.value,
  });
}

async function scrollToBottom() {
  await nextTick();

  if (!messagesElement.value) {
    return;
  }

  messagesElement.value.scrollTop =
    messagesElement.value.scrollHeight;
}

watch(
  () => [
    messages.value.length,
    chatLoading.value,
  ],
  scrollToBottom,
);
</script>

<template>
  <aside class="chat card">
    <div class="chat-head">
      <div>
        <img
          src="/logo.png"
          alt="꿈돌이"
        >

        <strong>꿈돌이 챗봇</strong>
      </div>

      <div class="chat-head-actions">
        <button
          type="button"
          aria-label="대화 초기화"
          title="대화 초기화"
          @click="resetChat"
        >
          ↻
        </button>

        <button
          type="button"
          aria-label="챗봇 닫기"
          title="챗봇 닫기"
          @click="emit('close')"
        >
          ×
        </button>
      </div>
    </div>

    <div
      v-if="hasActiveFilter"
      class="chat-filter-context"
    >
      <span>현재 추천 조건</span>

      <strong>
        {{ activeFilterText }}
      </strong>
    </div>

    <div
      ref="messagesElement"
      class="messages"
    >
      <ChatMessage
        v-for="message in messages"
        :key="message.id"
        :message="message"
      />

      <div
        v-if="chatLoading"
        class="bubble bot chat-loading"
        aria-label="꿈돌이가 답변을 작성하고 있습니다"
      >
        <span></span>
        <span></span>
        <span></span>
      </div>
    </div>

    <div
      v-if="chatError"
      class="chat-error"
    >
      {{ chatError }}
    </div>

    <form
      class="chat-form"
      @submit.prevent="handleSubmit"
    >
      <input
        v-model="chatInput"
        type="text"
        maxlength="500"
        placeholder="메시지를 입력하세요..."
        aria-label="챗봇 메시지"
        :disabled="chatLoading"
      >

      <button
        type="submit"
        aria-label="메시지 보내기"
        :disabled="
          chatLoading ||
          !chatInput.trim()
        "
      >
        {{ chatLoading ? "…" : "➤" }}
      </button>
    </form>
  </aside>
</template>