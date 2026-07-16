<template>
  <aside
    class="floating-player"
    :class="{
      playing: isPlaying,
      expanded: isExpanded,
    }"
  >
    <audio
      ref="audioRef"
      :src="currentTrack.src"
      preload="metadata"
      @loadedmetadata="handleLoadedMetadata"
      @timeupdate="handleTimeUpdate"
      @ended="playNext"
    />

    <!-- 접힌 상태에서도 보이는 기본 영역 -->
    <div class="player-main">
      <button
        type="button"
        class="mascot-button"
        :aria-label="isExpanded ? '플레이어 접기' : '플레이어 펼치기'"
        @click="isExpanded = !isExpanded"
      >
        <span class="mascot">🍞</span>
        <span v-if="isPlaying" class="note note-one">♪</span>
        <span v-if="isPlaying" class="note note-two">♫</span>
      </button>

      <div class="track-info">
        <span class="station">꿈돌이 FM</span>
        <strong :title="currentTrack.title">
          {{ currentTrack.title }}
        </strong>
      </div>

      <button
        type="button"
        class="play-button"
        :aria-label="isPlaying ? '일시정지' : '재생'"
        @click="togglePlay"
      >
        {{ isPlaying ? "Ⅱ" : "▶" }}
      </button>

      <button
        type="button"
        class="expand-button"
        :aria-label="isExpanded ? '플레이어 접기' : '플레이어 펼치기'"
        @click="isExpanded = !isExpanded"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="m7 10 5 5 5-5"
            :class="{ rotated: isExpanded }"
          />
        </svg>
      </button>
    </div>

    <!-- 펼친 상태에서만 표시 -->
    <div v-if="isExpanded" class="player-detail">
      <div class="progress-row">
        <span>{{ formatTime(currentTime) }}</span>

        <input
          type="range"
          min="0"
          :max="duration || 0"
          step="0.1"
          :value="currentTime"
          aria-label="음악 재생 위치"
          @input="seekTrack"
        />

        <span>{{ formatTime(duration) }}</span>
      </div>

      <div class="detail-controls">
        <button
          type="button"
          aria-label="이전 곡"
          @click="playPrevious"
        >
          ⏮
        </button>

        <button
          type="button"
          aria-label="다음 곡"
          @click="playNext"
        >
          ⏭
        </button>

        <div class="volume-control">
          <button
            type="button"
            :aria-label="isMuted ? '음소거 해제' : '음소거'"
            @click="toggleMute"
          >
            {{ volumeIcon }}
          </button>

          <input
            type="range"
            min="0"
            max="1"
            step="0.01"
            :value="volume"
            aria-label="볼륨"
            @input="changeVolume"
          />
        </div>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref } from "vue";

const tracks = [
  {
    title: "성심당 행진곡",
    src: "/music/성심당_악단_성심당_행진곡.mp3",
  },
];

const audioRef = ref(null);

const currentTrackIndex = ref(0);
const isPlaying = ref(false);
const isExpanded = ref(false);

const currentTime = ref(0);
const duration = ref(0);

const volume = ref(0.65);
const previousVolume = ref(0.65);
const isMuted = ref(false);

const currentTrack = computed(() => {
  return tracks[currentTrackIndex.value];
});

const volumeIcon = computed(() => {
  if (isMuted.value || volume.value === 0) {
    return "🔇";
  }

  if (volume.value < 0.4) {
    return "🔈";
  }

  if (volume.value < 0.75) {
    return "🔉";
  }

  return "🔊";
});

const togglePlay = async () => {
  const audio = audioRef.value;

  if (!audio) {
    return;
  }

  try {
    if (audio.paused) {
      audio.volume = volume.value;
      audio.muted = isMuted.value;

      await audio.play();
      isPlaying.value = true;
    } else {
      audio.pause();
      isPlaying.value = false;
    }
  } catch (error) {
    console.error("음악 재생 실패:", error);
    isPlaying.value = false;
  }
};

const handleLoadedMetadata = () => {
  const audio = audioRef.value;

  if (!audio) {
    return;
  }

  duration.value = Number.isFinite(audio.duration)
    ? audio.duration
    : 0;

  audio.volume = volume.value;
};

const handleTimeUpdate = () => {
  const audio = audioRef.value;

  if (!audio) {
    return;
  }

  currentTime.value = audio.currentTime;
};

const seekTrack = (event) => {
  const audio = audioRef.value;
  const nextTime = Number(event.target.value);

  if (!audio || Number.isNaN(nextTime)) {
    return;
  }

  audio.currentTime = nextTime;
  currentTime.value = nextTime;
};

const changeVolume = (event) => {
  const audio = audioRef.value;
  const nextVolume = Number(event.target.value);

  if (!audio || Number.isNaN(nextVolume)) {
    return;
  }

  volume.value = nextVolume;
  audio.volume = nextVolume;

  if (nextVolume > 0) {
    previousVolume.value = nextVolume;
    isMuted.value = false;
    audio.muted = false;
  } else {
    isMuted.value = true;
  }
};

const toggleMute = () => {
  const audio = audioRef.value;

  if (!audio) {
    return;
  }

  if (isMuted.value || volume.value === 0) {
    const restoredVolume =
      previousVolume.value > 0
        ? previousVolume.value
        : 0.65;

    volume.value = restoredVolume;
    audio.volume = restoredVolume;
    audio.muted = false;
    isMuted.value = false;
  } else {
    previousVolume.value = volume.value;
    audio.muted = true;
    isMuted.value = true;
  }
};

const changeTrack = async (direction) => {
  const audio = audioRef.value;

  if (!audio) {
    return;
  }

  const shouldContinuePlaying = isPlaying.value;

  currentTrackIndex.value =
    (
      currentTrackIndex.value +
      direction +
      tracks.length
    ) % tracks.length;

  currentTime.value = 0;
  duration.value = 0;

  await nextTick();

  audio.load();

  if (shouldContinuePlaying) {
    try {
      audio.volume = volume.value;
      audio.muted = isMuted.value;

      await audio.play();
      isPlaying.value = true;
    } catch (error) {
      console.error("곡 변경 후 재생 실패:", error);
      isPlaying.value = false;
    }
  }
};

const playPrevious = () => {
  changeTrack(-1);
};

const playNext = () => {
  changeTrack(1);
};

const formatTime = (seconds) => {
  if (!Number.isFinite(seconds) || seconds < 0) {
    return "00:00";
  }

  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = Math.floor(seconds % 60);

  return `${String(minutes).padStart(2, "0")}:${String(
    remainingSeconds
  ).padStart(2, "0")}`;
};

onBeforeUnmount(() => {
  audioRef.value?.pause();
});
</script>

<style scoped>
/* =========================
   Floating Player
========================= */

.floating-player {
  position: fixed;
  bottom: 28px;
  left: 28px;
  z-index: 120;

  width: 330px;
  overflow: hidden;

  border: 1px solid rgba(91, 48, 29, 0.13);
  border-radius: 30px;
  background: rgba(255, 252, 243, 0.97);

  box-shadow:
    0 18px 44px rgba(62, 30, 18, 0.16),
    inset 0 2px 0 rgba(255, 255, 255, 0.95);

  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);

  transition:
    transform 0.25s ease,
    box-shadow 0.25s ease;
}

.floating-player:hover {
  transform: translateY(-3px);

  box-shadow:
    0 23px 50px rgba(62, 30, 18, 0.22),
    inset 0 2px 0 rgba(255, 255, 255, 0.95);
}

/* =========================
   Main Area
========================= */

.player-main {
  min-height: 76px;
  padding: 11px 13px;

  display: grid;
  grid-template-columns: 50px minmax(0, 1fr) 50px 28px;
  align-items: center;
  gap: 9px;
}

.mascot-button,
.play-button,
.expand-button,
.detail-controls button {
  display: grid;
  padding: 0;
  place-items: center;

  border: 0;
  cursor: pointer;
}

/* =========================
   Mascot
========================= */

.mascot-button {
  position: relative;

  width: 50px;
  height: 50px;

  border-radius: 18px;
  background:
    radial-gradient(
      circle at 35% 28%,
      #ffffff,
      #fff2c9
    );

  box-shadow:
    inset 0 -4px 0 rgba(243, 155, 35, 0.13),
    0 7px 14px rgba(80, 44, 24, 0.11);

  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease;
}

.mascot-button:hover {
  transform: translateY(-2px);

  box-shadow:
    inset 0 -4px 0 rgba(243, 155, 35, 0.15),
    0 9px 18px rgba(80, 44, 24, 0.14);
}

.mascot {
  font-size: 26px;
  line-height: 1;
}

/* =========================
   Floating Notes
========================= */

.note {
  position: absolute;

  color: #f39b23;

  font-size: 14px;
  font-weight: 900;

  pointer-events: none;
}

.note-one {
  top: -4px;
  left: -3px;

  animation: floating-note 1.6s ease-out infinite;
}

.note-two {
  top: 2px;
  right: -7px;

  animation: floating-note 1.6s ease-out 0.6s infinite;
}

/* =========================
   Track Information
========================= */

.track-info {
  min-width: 0;
}

.station {
  display: block;

  margin-bottom: 3px;

  color: #f39b23;

  font-size: 10px;
  font-weight: 900;
  letter-spacing: 0.03em;
}

.track-info strong {
  display: block;
  overflow: hidden;

  color: #3e1e12;

  font-size: 13px;
  font-weight: 900;
  line-height: 1.35;

  text-overflow: ellipsis;
  white-space: nowrap;
}

/* =========================
   Play Button
========================= */

.play-button {
  width: 50px;
  height: 50px;

  border-radius: 50%;
  background:
    linear-gradient(
      145deg,
      #75432a,
      #512817
    );
  color: white;

  font-size: 14px;
  line-height: 1;

  box-shadow:
    0 9px 18px rgba(62, 30, 18, 0.22),
    inset 0 2px 3px rgba(255, 255, 255, 0.18);

  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease,
    background 0.2s ease;
}

.play-button:hover {
  transform: translateY(-2px) scale(1.06);

  box-shadow:
    0 12px 22px rgba(62, 30, 18, 0.27),
    inset 0 2px 3px rgba(255, 255, 255, 0.18);
}

.play-button:active {
  transform: scale(0.95);
}

/* =========================
   Expand Button
========================= */

.expand-button {
  width: 28px;
  height: 28px;

  border-radius: 50%;
  background: transparent;
  color: #7d6a5e;

  transition:
    transform 0.2s ease,
    background-color 0.2s ease;
}

.expand-button:hover {
  background: #fff2d4;
  transform: translateY(-1px);
}

.expand-button svg {
  width: 18px;
  height: 18px;

  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.expand-button path {
  transform-origin: center;

  transition: transform 0.2s ease;
}

.expand-button path.rotated {
  transform: rotate(180deg);
}

/* =========================
   Expanded Detail
========================= */

.player-detail {
  padding: 0 16px 16px;

  border-top: 1px solid rgba(234, 217, 196, 0.75);

  animation: detail-open 0.2s ease-out;
}

/* =========================
   Progress Bar
========================= */

.progress-row {
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr) 36px;
  align-items: center;
  gap: 9px;

  padding-top: 15px;
}

.progress-row span {
  color: #a27c66;

  font-size: 10px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

/* range 공통 */

.progress-row input,
.volume-control input {
  width: 100%;
  height: 18px;
  margin: 0;
  padding: 0;

  -webkit-appearance: none;
  appearance: none;

  border: 0;
  outline: none;
  background: transparent;

  cursor: pointer;
}

/* Chrome / Edge / Safari 트랙 */

.progress-row input::-webkit-slider-runnable-track,
.volume-control input::-webkit-slider-runnable-track {
  height: 8px;

  border-radius: 999px;
}

.progress-row input::-webkit-slider-runnable-track {
  background: #5d5d5d;
}

.volume-control input::-webkit-slider-runnable-track {
  background: #9c6424;
}

/* Chrome / Edge / Safari 손잡이 */

.progress-row input::-webkit-slider-thumb,
.volume-control input::-webkit-slider-thumb {
  width: 18px;
  height: 18px;
  margin-top: -5px;

  -webkit-appearance: none;
  appearance: none;

  border: 3px solid #fffaf0;
  border-radius: 50%;
  background: #f39b23;

  box-shadow:
    0 3px 8px rgba(62, 30, 18, 0.22);

  cursor: pointer;

  transition:
    transform 0.15s ease,
    box-shadow 0.15s ease;
}

.progress-row input::-webkit-slider-thumb:hover,
.volume-control input::-webkit-slider-thumb:hover {
  transform: scale(1.13);

  box-shadow:
    0 4px 11px rgba(62, 30, 18, 0.28);
}

/* Firefox 트랙 */

.progress-row input::-moz-range-track,
.volume-control input::-moz-range-track {
  height: 8px;

  border: 0;
  border-radius: 999px;
}

.progress-row input::-moz-range-track {
  background: #5d5d5d;
}

.volume-control input::-moz-range-track {
  background: #9c6424;
}

/* Firefox 손잡이 */

.progress-row input::-moz-range-thumb,
.volume-control input::-moz-range-thumb {
  width: 14px;
  height: 14px;

  border: 3px solid #fffaf0;
  border-radius: 50%;
  background: #f39b23;

  box-shadow:
    0 3px 8px rgba(62, 30, 18, 0.22);

  cursor: pointer;
}

/* 키보드 포커스 */

.progress-row input:focus-visible,
.volume-control input:focus-visible {
  border-radius: 999px;
  box-shadow: 0 0 0 3px rgba(243, 155, 35, 0.2);
}

/* =========================
   Detail Controls
========================= */

.detail-controls {
  margin-top: 12px;

  display: flex;
  align-items: center;
  gap: 7px;
}

.detail-controls > button,
.volume-control button {
  width: 40px;
  height: 40px;

  border-radius: 50%;
  background:
    linear-gradient(
      145deg,
      #fff9ea,
      #ffedc5
    );
  color: #5b301d;

  font-size: 13px;

  box-shadow:
    0 5px 10px rgba(62, 30, 18, 0.08),
    inset 0 2px 2px rgba(255, 255, 255, 0.9);

  transition:
    transform 0.18s ease,
    background 0.18s ease,
    box-shadow 0.18s ease;
}

.detail-controls > button:hover,
.volume-control button:hover {
  transform: translateY(-2px) scale(1.05);
  background:
    linear-gradient(
      145deg,
      #fff6dc,
      #ffe2a2
    );

  box-shadow:
    0 7px 14px rgba(62, 30, 18, 0.12),
    inset 0 2px 2px rgba(255, 255, 255, 0.9);
}

.detail-controls > button:active,
.volume-control button:active {
  transform: scale(0.94);
}

/* =========================
   Volume Control
========================= */

.volume-control {
  min-width: 0;
  margin-left: auto;

  display: grid;
  grid-template-columns: 40px 80px;
  align-items: center;
  gap: 7px;
}

/* =========================
   Playing Animation
========================= */

.floating-player.playing .mascot-button {
  animation: mascot-dance 1.25s ease-in-out infinite;
}

/* =========================
   Animations
========================= */

@keyframes mascot-dance {
  0%,
  100% {
    transform: translateY(0) rotate(0);
  }

  50% {
    transform: translateY(-3px) rotate(-3deg);
  }
}

@keyframes floating-note {
  0% {
    opacity: 0;
    transform: translateY(4px) scale(0.8);
  }

  35% {
    opacity: 1;
  }

  100% {
    opacity: 0;
    transform: translateY(-16px) scale(1.08);
  }
}

@keyframes detail-open {
  from {
    opacity: 0;
    transform: translateY(-5px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* =========================
   Mobile
========================= */

@media (max-width: 700px) {
  .floating-player {
    right: 14px;
    bottom: 14px;
    left: 14px;

    width: auto;

    border-radius: 26px;
  }

  .player-main {
    min-height: 70px;
    padding: 10px 11px;

    grid-template-columns:
      46px
      minmax(0, 1fr)
      46px
      26px;
    gap: 7px;
  }

  .mascot-button {
    width: 46px;
    height: 46px;

    border-radius: 16px;
  }

  .mascot {
    font-size: 24px;
  }

  .play-button {
    width: 46px;
    height: 46px;
  }

  .volume-control {
    grid-template-columns: 38px 70px;
  }

  .detail-controls > button,
  .volume-control button {
    width: 38px;
    height: 38px;
  }
}

@media (max-width: 420px) {
  .floating-player {
    right: 10px;
    bottom: 10px;
    left: 10px;
  }

  .station {
    font-size: 9px;
  }

  .track-info strong {
    font-size: 12px;
  }

  .player-detail {
    padding-right: 13px;
    padding-left: 13px;
  }

  .volume-control {
    grid-template-columns: 36px 58px;
  }

  .detail-controls > button,
  .volume-control button {
    width: 36px;
    height: 36px;
  }
}
</style>