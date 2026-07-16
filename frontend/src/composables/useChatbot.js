import { nextTick, ref } from "vue";
import { requestChat } from "../services/chatApi";

const INITIAL_MESSAGES = [
  {
    id: 1,
    role: "bot",
    text: "안녕하세요! 저는 꿈돌이에요. 대전의 빵집을 추천해드릴게요.",
  },
];

export function useChatbot({
  onPlacesReceived,
  onReset,
} = {}) {
  const chatInput = ref("");
  const chatLoading = ref(false);
  const chatError = ref("");
  const messages = ref([...INITIAL_MESSAGES]);

  function createHistory() {
    return messages.value
      .slice(-6)
      .map((message) => ({
        role:
          message.role === "bot"
            ? "assistant"
            : "user",
        content: message.text,
      }));
  }

  function addMessage(role, text) {
    messages.value.push({
      id: `${Date.now()}-${Math.random()}`,
      role,
      text,
    });
  }

  async function sendChat({
    district = null,
    bakeryType = null,
  } = {}) {
    const value = chatInput.value.trim();

    if (!value || chatLoading.value) {
      return;
    }

    const history = createHistory();

    addMessage("user", value);

    chatInput.value = "";
    chatLoading.value = true;
    chatError.value = "";

    try {
      const data = await requestChat({
        message: value,
        district,
        bakeryType,
        history,
      });

      addMessage(
        "bot",
        data.answer ||
          "답변을 생성하지 못했어요.",
      );

      if (
        Array.isArray(data.places) &&
        typeof onPlacesReceived === "function"
      ) {
        onPlacesReceived(data.places);
      }
    } catch (error) {
      console.error("챗봇 요청 실패:", error);

      chatError.value =
        error instanceof Error
          ? error.message
          : "챗봇 요청 중 오류가 발생했어요.";

      addMessage(
        "bot",
        "지금은 답변을 불러오지 못했어요. 잠시 후 다시 시도해주세요.",
      );
    } finally {
      chatLoading.value = false;
      await nextTick();
    }
  }

  function resetChat() {
    messages.value = [...INITIAL_MESSAGES];
    chatInput.value = "";
    chatError.value = "";

    if (typeof onReset === "function") {
      onReset();
    }
  }

  return {
    chatInput,
    chatLoading,
    chatError,
    messages,
    sendChat,
    resetChat,
  };
}