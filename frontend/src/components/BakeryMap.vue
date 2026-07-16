<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { loadNaverMaps } from "../composables/useNaverMaps";

/* =========================
   Props / Emits
========================= */

const props = defineProps({
  // 지도에 표시할 빵집 목록 (lat, lng 필수)
  bakeries: {
    type: Array,
    default: () => [],
  },
  // 백엔드가 내려준 지도 중심/줌 ({ lat, lng, zoom, placeId } | null)
  // 있으면 이 값이 카메라의 단일 진실 공급원(SSOT)이 됨
  center: {
    type: Object,
    default: null,
  },
  // 현재 선택된 빵집 id
  selectedId: {
    type: [Number, String],
    default: null,
  },
});

const emit = defineEmits(["select"]);

/* =========================
   지도 상태
========================= */

// 백엔드 응답이 없을 때만 쓰는 폴백: 성심당 본점
const SUNGSIMDANG = { lat: 36.3277, lng: 127.4273 };
const DEFAULT_ZOOM = 15;

const mapEl = ref(null);
const mapError = ref("");

let maps = null;
let map = null;
const markerById = new Map();

/* =========================
   커스텀 마커
========================= */

function markerHtml(bakery, isActive) {
  return `
    <div class="bakery-marker ${isActive ? "is-active" : ""}">
      <span class="bakery-marker-badge">${bakery.markerIcon ?? "🍞"}</span>
      <span class="bakery-marker-label">${bakery.name}</span>
    </div>
  `;
}

function markerIcon(bakery, isActive) {
  return {
    content: markerHtml(bakery, isActive),
    anchor: new maps.Point(20, 40),
  };
}

function createMarker(bakery) {
  const marker = new maps.Marker({
    position: new maps.LatLng(bakery.lat, bakery.lng),
    map,
    title: bakery.name,
    icon: markerIcon(bakery, bakery.id === props.selectedId),
  });

  maps.Event.addListener(marker, "click", () => {
    emit("select", bakery);
  });

  return marker;
}

function renderMarkers() {
  if (!map) {
    return;
  }

  markerById.forEach((marker) => marker.setMap(null));
  markerById.clear();

  props.bakeries
    .filter((bakery) => bakery.lat != null && bakery.lng != null)
    .forEach((bakery) => {
      markerById.set(bakery.id, createMarker(bakery));
    });
}

/* =========================
   카메라 이동
   우선순위: 백엔드 center > 마커 bounds 자동 fit
========================= */

function updateCamera() {
  if (!map) {
    return;
  }

  // 1) 백엔드가 중심/줌을 지정했으면 그대로 따름
  //    (초기: 성심당 + ZOOM_ALL / 구 필터: 평균점 + ZOOM_DISTRICT 줌아웃)
  if (props.center?.lat != null && props.center?.lng != null) {
    // map.morph(
    //  new maps.LatLng(props.center.lat, props.center.lng),
    //  props.center.zoom ?? DEFAULT_ZOOM,
    // );
    map.panTo(new maps.LatLng(props.center.lat, props.center.lng), {
      duration: 500,
      easing: "easeOutCubic",
    });
    return;
  }

  // 2) center가 없으면 마커 전체가 보이도록 자동 fit
  fitToMarkers();
}

function fitToMarkers() {
  if (!map || props.bakeries.length === 0) {
    return;
  }

  if (props.bakeries.length === 1) {
    const only = props.bakeries[0];
    map.morph(new maps.LatLng(only.lat, only.lng), 16);
    return;
  }

  const bounds = new maps.LatLngBounds();

  props.bakeries.forEach((bakery) => {
    bounds.extend(new maps.LatLng(bakery.lat, bakery.lng));
  });

  map.panToBounds(
    bounds,
    { duration: 500, easing: "easeOutCubic" },
    { top: 90, right: 60, bottom: 140, left: 60 },
  );
}

function highlightSelected(selectedId) {
  markerById.forEach((marker, id) => {
    const bakery = props.bakeries.find((item) => item.id === id);

    if (!bakery) {
      return;
    }

    const isActive = id === selectedId;

    marker.setIcon(markerIcon(bakery, isActive));
    marker.setZIndex(isActive ? 100 : 1);
  });

  const selected = props.bakeries.find((item) => item.id === selectedId);

  if (selected) {
    map.panTo(new maps.LatLng(selected.lat, selected.lng), {
      duration: 400,
      easing: "easeOutCubic",
    });
  }
}

/* =========================
   외부(부모)에서 쓰는 메서드
========================= */

function moveTo(lat, lng, zoom = 16) {
  if (!map) {
    return;
  }

  map.morph(new maps.LatLng(lat, lng), zoom);
}

defineExpose({ moveTo, fitToMarkers });

/* =========================
   라이프사이클 / 반응성
========================= */

onMounted(async () => {
  try {
    maps = await loadNaverMaps();
  } catch (error) {
    mapError.value = error.message;
    return;
  }

  map = new maps.Map(mapEl.value, {
    center: new maps.LatLng(
      props.center?.lat ?? SUNGSIMDANG.lat,
      props.center?.lng ?? SUNGSIMDANG.lng,
    ),
    zoom: props.center?.zoom ?? DEFAULT_ZOOM,
    zoomControl: true,
    zoomControlOptions: {
      position: maps.Position.TOP_RIGHT,
    },
  });

  renderMarkers();
});

// 목록이 바뀌면: 마커 재렌더링 + 카메라 갱신
watch(
  () => props.bakeries,
  () => {
    renderMarkers();
    updateCamera();
  },
);

// 백엔드 center가 바뀌면 카메라만 이동 (검색/필터 응답마다 새 객체가 옴)
watch(
  () => props.center,
  () => updateCamera(),
);

// 선택된 빵집이 바뀌면 마커 강조 + 부드러운 패닝
watch(
  () => props.selectedId,
  (selectedId) => {
    if (map) {
      highlightSelected(selectedId);
    }
  },
);

onBeforeUnmount(() => {
  markerById.forEach((marker) => marker.setMap(null));
  markerById.clear();

  map?.destroy();
  map = null;
});
</script>

<template>
  <div class="bakery-map">
    <div ref="mapEl" class="bakery-map-canvas"></div>

    <div v-if="mapError" class="bakery-map-error">
      <strong>지도를 불러오지 못했어요.</strong>

      <p>{{ mapError }}</p>
    </div>
  </div>
</template>

<style scoped>
.bakery-map {
  position: absolute;
  inset: 0;
  z-index: 1;
}

.bakery-map-canvas {
  width: 100%;
  height: 100%;
}

.bakery-map-error {
  position: absolute;
  inset: 0;
  z-index: 5;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 24px;
  text-align: center;
  background: rgba(255, 255, 255, 0.92);
}
</style>

<!-- 마커는 지도에 innerHTML로 삽입되므로 scoped를 쓰면 스타일이 적용되지 않음 -->
<style>
.bakery-marker {
  display: flex;
  flex-direction: column;
  align-items: center;
  cursor: pointer;
  user-select: none;
}

.bakery-marker-badge {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  font-size: 20px;
  background: #fff;
  border: 3px solid #f4a259;
  border-radius: 50% 50% 50% 6px;
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.18);
  transform: rotate(-8deg);
  transition:
    transform 0.2s ease,
    border-color 0.2s ease;
}

.bakery-marker-label {
  margin-top: 4px;
  padding: 2px 8px;
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
  color: #5b3a1e;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 999px;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12);
}

.bakery-marker.is-active .bakery-marker-badge {
  border-color: #e2711d;
  transform: rotate(0deg) scale(1.18);
}

.bakery-marker.is-active .bakery-marker-label {
  color: #fff;
  background: #e2711d;
}
</style>
