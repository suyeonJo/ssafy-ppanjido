/**
 * NAVER Maps JavaScript API v3 (Web Dynamic Map) 동적 로더
 * - 최초 1회만 스크립트를 삽입하고, 이후에는 같은 Promise를 재사용
 * - 인증 실패(navermap_authFailure)를 명시적으로 감지
 */
let loadPromise = null;

export function loadNaverMaps() {
  if (window.naver?.maps) {
    return Promise.resolve(window.naver.maps);
  }

  if (loadPromise) {
    return loadPromise;
  }

  loadPromise = new Promise((resolve, reject) => {
    // Open API 인증 실패 시 네이버 지도가 호출하는 전역 훅
    window.navermap_authFailure = () => {
      loadPromise = null;
      reject(
        new Error(
          "네이버 지도 인증 실패: Client ID 또는 콘솔에 등록한 서비스 URL을 확인하세요.",
        ),
      );
    };

    const script = document.createElement("script");

    script.src = `https://oapi.map.naver.com/openapi/v3/maps.js?ncpKeyId=${
      import.meta.env.VITE_NAVER_MAP_CLIENT_ID
    }`;
    script.async = true;

    script.onload = () => resolve(window.naver.maps);

    script.onerror = () => {
      loadPromise = null;
      reject(new Error("네이버 지도 스크립트 로드 실패"));
    };

    document.head.appendChild(script);
  });

  return loadPromise;
}
