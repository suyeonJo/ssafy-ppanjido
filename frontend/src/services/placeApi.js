// src/services/placeApi.js
// 빵집 API. 백엔드 응답(snake_case)을 프론트 형태(camelCase)로 변환해서 반환.

import { request } from "./api";

/** 백엔드 PlaceOut -> 프론트 bakery 형태 변환 */
export function toBakery(place) {
  return {
    id: place.id,
    name: place.name,
    district: place.district,
    address: place.address ?? place.jibun_address ?? "",
    phone: place.phone,
    types: place.types ?? [],
    markerIcon: place.marker_icon ?? "🍞",
    lat: place.latitude,
    lng: place.longitude,
    rating: place.rating ?? 0,
    reviewCount: place.review_count ?? 0,
    menus: (place.menus ?? []).map((m) => m.name),
  };
}

/** 백엔드 MapCenter -> 프론트 center 형태 변환 */
function toCenter(center) {
  if (!center) return null;
  return {
    lat: center.latitude,
    lng: center.longitude,
    zoom: center.zoom,
    placeId: center.place_id,
  };
}

/**
 * 구역 필터 조회.
 * GET /places/filter?district=대덕구  (기본 "전체" -> 성심당 본점 중심)
 * 반환: { district, center: {lat,lng,zoom,placeId}, bakeries: [...] }
 */
export async function fetchPlacesByDistrict(district = "전체", bakeryType = "전체") {
  const params = new URLSearchParams({ district, bakery_type: bakeryType });
  const data = await request(`/places/filter?${params}`);
  return {
    district: data.district,
    center: toCenter(data.center),
    bakeries: data.results.map(toBakery),
  };
}

/**
 * 검색 (이름 우선 -> 메뉴).
 * GET /places/search?q=소금빵
 * 반환: { matchType: "name"|"menu"|"none", center, bakeries }
 * - name: center = 연관도 1위 가게 / menu: center = 랜덤 1곳
 */
export async function searchPlaces(q) {
  const params = new URLSearchParams({ q });
  const data = await request(`/places/search?${params}`);
  return {
    matchType: data.match_type,
    center: toCenter(data.center),
    bakeries: data.results.map(toBakery),
  };
}

/** 단건 조회. GET /places/{id} */
export async function fetchPlace(placeId) {
  const data = await request(`/places/${placeId}`);
  return toBakery(data);
}
