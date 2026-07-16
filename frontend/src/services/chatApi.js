import { request } from "./api";

/**
 * 챗봇 대화 요청
 *
 * POST /chat
 *
 * district와 bakeryType은 지도에서 선택한
 * 필터 조건이며, 백엔드 DB 조회 조건으로 사용한다.
 */
export async function requestChat({
  message,
  district = null,
  bakeryType = null,
  history = [],
}) {
  return request("/chat", {
    method: "POST",

    body: JSON.stringify({
      message,
      district,
      bakery_type: bakeryType,
      history,
    }),
  });
}