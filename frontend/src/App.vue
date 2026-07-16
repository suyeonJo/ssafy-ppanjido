<script setup>
import { computed, nextTick, onMounted, ref, watch } from "vue";  // onMounted 추가
import { fetchPlace, fetchPlacesByDistrict, searchPlaces } from "./services/placeApi";
import { fetchReviews, createReview, updateReview, deleteReview } from "./services/reviewApi";
import * as postApi from "./services/postApi";  // 게시글/댓글 (로컬 함수명과 충돌 방지용 네임스페이스)
import BakeryMap from "./components/BakeryMap.vue";
import ChatbotPanel from "./components/chatbot/ChatbotPanel.vue";
import MusicPlayer from "./components/MusicPlayer.vue"; // 플레이어

/* =========================
   페이지 상태
========================= */

const page = ref("home");
const rating = ref(0);
const reviewAuthor = ref("");    // 리뷰 작성자명
const reviewContent = ref("");   // 리뷰 내용
const reviewPassword = ref("");  // 수정·삭제용 비밀번호
const editingReview = ref(null); // 수정 중인 리뷰 (null이면 새 리뷰 작성 모드)

/* =========================
   지도·챗봇 상태
========================= */

const chatOpen = ref(false);

const locationLoading = ref(false);
const locationMessage = ref("");

const bakeryMapRef = ref(null);
const chatbotPlaces = ref([]);

function normalizeChatbotPlace(place) {
  return {
    id: place.id,
    name: place.name,
    district: place.district ?? "",
    address: place.address ?? "",
    jibunAddress: place.jibun_address ?? "",
    phone: place.phone ?? null,
    types: Array.isArray(place.types) ? place.types : [],
    markerIcon: place.marker_icon ?? "🍞",
    lat: Number(place.latitude),
    lng: Number(place.longitude),
    rating: Number(place.rating ?? 0),
    reviewCount: Number(place.review_count ?? 0),
    menus: Array.isArray(place.menus) ? place.menus : [],
  };
}

async function handleChatbotPlaces(places) {
  if (!Array.isArray(places)) {
    chatbotPlaces.value = [];
    return;
  }

  chatbotPlaces.value = places
    .map(normalizeChatbotPlace)
    .filter(
      (place) =>
        Number.isFinite(place.lat) &&
        Number.isFinite(place.lng),
    );

  if (chatbotPlaces.value.length === 0) {
    return;
  }

  selectedPlace.value = chatbotPlaces.value[0];

  await nextTick();
  bakeryMapRef.value?.fitToMarkers();
}

async function resetChatbotPlaces() {
  chatbotPlaces.value = [];

  if (bakeries.value.length > 0) {
    selectedPlace.value = bakeries.value[0];
  }

  await nextTick();
  bakeryMapRef.value?.fitToMarkers();
}

/* =========================
   지도 검색·필터 상태
========================= */

const mapSearchQuery = ref("");
const filterOpen = ref(false);

const selectedDistrict = ref("전체");
const selectedBakeryType = ref("전체");

const districts = ["전체", "동구", "중구", "서구", "유성구", "대덕구"];

const bakeryTypes = ["전체", "종합", "빵", "케이크", "떡"];

/* =========================
   빵집 데이터
   ※ 추후 FastAPI(GET /api/bakeries)에서 받아올 형태와 동일하게 유지
========================= */

const bakeries = ref([]);
const mapCenter = ref(null); // 백엔드가 주는 { lat, lng, zoom, placeId }

const selectedPlace = ref(null);

/* 초기 상태: 성심당 하나만, 성심당 중심 */
async function loadInitial() {
  chatbotPlaces.value = [];

  const { center, bakeries: list } = await fetchPlacesByDistrict("전체");

  // 백엔드가 지정한 center place(성심당)만 남김
  const sungsimdang =
    list.find((b) => b.id === center?.placeId) ?? list[0] ?? null;

  bakeries.value = sungsimdang ? [sungsimdang] : [];
  mapCenter.value = center;
  selectedPlace.value = sungsimdang;
}

onMounted(loadInitial);

/* =========================
   커뮤니티 데이터 — postApi.js 연결 완료 (서버 CRUD)
========================= */

const reviews = ref([]);   // 선택된 빵집의 리뷰 목록 (API로 채움)

/* 전체 평점 & 별점 분포 그래프 — "우리 서비스 이용자 리뷰"만 집계.
   크롤링 원본(가중평균)과 무관하게, 리뷰가 없으면 0.0 / 막대 모두 0%. */
const reviewStats = computed(() => {
  const list = reviews.value;
  const count = list.length;
  // 별점별 개수 (index 0 = 5점 ... index 4 = 1점)
  const buckets = [0, 0, 0, 0, 0];
  let sum = 0;
  for (const r of list) {
    sum += r.rating;
    if (r.rating >= 1 && r.rating <= 5) buckets[5 - r.rating] += 1;
  }
  return {
    count,
    average: count ? Math.round((sum / count) * 10) / 10 : 0,   // 소수 1자리, 없으면 0
    // 각 별점의 비율(%) — 리뷰 없으면 전부 0
    percents: buckets.map((n) => (count ? Math.round((n / count) * 100) : 0)),
  };
});

/* =========================
   커뮤니티 상태
========================= */

const query = ref("");
const activeCategory = ref("전체");
const currentPage = ref(1);

const postsPerPage = 3;

const categories = [
  "전체",
  "자유게시판",
  "맛집추천",
  "빵지순례",
  "질문/답변",
];

/* =========================
   커뮤니티 게시글 데이터
========================= */

const paginatedPosts = ref([]);  // 현재 페이지 게시글 (서버가 페이징)
const totalPages = ref(1);
const totalPosts = ref(0);

/* 목록 로드 — 검색·카테고리·페이지네이션 전부 서버(GET /posts)가 처리 */
async function loadPosts() {
  try {
    const data = await postApi.fetchPosts({
      category: activeCategory.value,
      keyword: query.value.trim(),
      page: currentPage.value,
      perPage: postsPerPage,
    });
    paginatedPosts.value = data.items;
    totalPages.value = data.totalPages;
    totalPosts.value = data.total;
  } catch (e) {
    console.error("게시글 목록 불러오기 실패:", e);
    paginatedPosts.value = [];
  }
}

onMounted(loadPosts);


/* =========================
   게시글 상세 상태
========================= */

const selectedPost = ref(null);

const postLiked = ref(false);
const commentAuthor = ref("");
const commentPassword = ref("");
const commentContent = ref("");

const postCategoryOpen = ref(false);
const postCategory = ref("자유게시판");

/* 게시글 작성/수정 폼 입력값 */
const postTitle = ref("");
const postContent = ref("");
const postAuthor = ref("");
const postPassword = ref("");
const editingPost = ref(null);  // 수정 중인 게시글 (null이면 새 글 작성 모드)

const postCategories = [
  "자유게시판",
  "맛집추천",
  "빵지순례",
  "질문/답변",
];



/* =========================
   지도 계산 속성
========================= */

const activeFilterCount = computed(() => {
  let count = 0;

  if (selectedDistrict.value !== "전체") {
    count += 1;
  }

  if (selectedBakeryType.value !== "전체") {
    count += 1;
  }

  return count;
});

const displayedBakeries = computed(() => {
  if (chatbotPlaces.value.length > 0) {
    return chatbotPlaces.value;
  }

  return bakeries.value;
});

/* =========================
   커뮤니티 계산 속성
========================= */

const selectedPostComments = ref([]);  // 선택된 게시글의 댓글 (서버에서 로드)

async function loadComments(postId) {
  try {
    selectedPostComments.value = await postApi.fetchComments(postId);
  } catch (e) {
    console.error("댓글 불러오기 실패:", e);
    selectedPostComments.value = [];
  }
}

/* =========================
   페이지 이동
========================= */

/* =========================
   새로고침 대응 — 현재 화면을 URL 해시에 기록/복원
   (라우터 없이 page 상태만 쓰므로, 해시가 없으면 새로고침 시 home으로 초기화됨)
========================= */

/* 현재 상태 -> 해시 문자열 (상세 화면은 id 포함) */
function hashForCurrentPage() {
  const p = page.value;
  if (p === "postDetail" && selectedPost.value) return `#post/${selectedPost.value.id}`;
  if ((p === "review" || p === "reviewWrite") && selectedPlace.value) {
    return `#${p}/${selectedPlace.value.id}`;
  }
  return `#${p}`;
}

watch([page, selectedPost, selectedPlace], () => {
  history.replaceState(null, "", hashForCurrentPage());
});

/* 첫 로드 시 해시를 읽어 화면 복원 */
async function restoreFromHash() {
  const hash = window.location.hash.slice(1);
  if (!hash || hash === "home") return;

  const [name, id] = hash.split("/");
  try {
    if (name === "post" && id) {
      selectedPost.value = await postApi.fetchPost(Number(id));
      await loadComments(Number(id));
      page.value = "postDetail";
    } else if ((name === "review" || name === "reviewWrite") && id) {
      selectedPlace.value = await fetchPlace(Number(id));
      reviews.value = await fetchReviews(Number(id));
      page.value = name;
    } else if (["map", "community", "postWrite"].includes(name)) {
      page.value = name;
    }
  } catch (e) {
    console.error("페이지 복원 실패:", e);  // 삭제된 글 등 -> home 유지
  }
}

onMounted(restoreFromHash);

function go(next) {
  page.value = next;
  filterOpen.value = false;

  if (next === "map") {
    chatOpen.value = false;
  }

  if (next === "community") {
    selectedPost.value = null;
    // TODO: loadPosts() — postApi 연결 시 여기서 목록 로드
  }

  window.scrollTo({
    top: 0,
    behavior: "smooth",
  });
}

function scrollMap() {
  document.querySelector("#map-snap")?.scrollIntoView({
    behavior: "smooth",
  });
}

/* =========================
   지도 기능
========================= */

function selectBakery(bakery) {
  selectedPlace.value = bakery;
}

async function openBakeryReview(bakery) {
  selectedPlace.value = bakery;
  go("review");
  try {
    reviews.value = await fetchReviews(bakery.id);
  } catch (e) {
    console.error("리뷰 목록 불러오기 실패:", e);
    reviews.value = [];
  }
}

/* 리뷰 폼 입력값 초기화 */
function resetReviewForm() {
  reviewAuthor.value = "";
  reviewContent.value = "";
  reviewPassword.value = "";
  rating.value = 0;
  editingReview.value = null;
}

/* "리뷰 작성하기" 클릭 -> 새 리뷰 모드로 폼 열기 */
function startNewReview() {
  resetReviewForm();
  go("reviewWrite");
}

/* 리뷰 카드의 "수정" 클릭 -> 기존 값 채워서 폼 열기 */
function startEditReview(review) {
  editingReview.value = review;
  rating.value = review.rating;
  reviewContent.value = review.content;
  reviewPassword.value = "";  // 본인 확인용으로 다시 입력받음
  go("reviewWrite");
}

/* 리뷰 카드의 "삭제" 클릭 -> 비밀번호 확인 후 삭제 */
async function removeReview(review) {
  const password = prompt("작성 시 입력한 비밀번호를 입력해주세요.");
  if (!password) return;
  try {
    await deleteReview(selectedPlace.value.id, review.id, password);
    reviews.value = await fetchReviews(selectedPlace.value.id);
  } catch (e) {
    alert(e.message || "리뷰 삭제에 실패했습니다.");
  }
}

/* 리뷰 폼 제출 -> 새 작성 or 수정 (SQLite 반영 후 목록 새로고침) */
async function submitReview() {
  if (!selectedPlace.value) return;
  const isEdit = editingReview.value !== null;

  if (!reviewContent.value.trim() || !reviewPassword.value || rating.value < 1
      || (!isEdit && !reviewAuthor.value.trim())) {
    alert("작성자·별점·내용·비밀번호를 모두 입력해주세요.");
    return;
  }
  try {
    if (isEdit) {
      await updateReview(selectedPlace.value.id, editingReview.value.id, {
        password: reviewPassword.value,
        rating: rating.value,
        content: reviewContent.value,
      });
    } else {
      await createReview(selectedPlace.value.id, {
        authorName: reviewAuthor.value,
        password: reviewPassword.value,
        rating: rating.value,
        content: reviewContent.value,
      });
    }
    // 저장 성공 -> 목록 갱신 & 입력 초기화 후 리뷰 화면으로
    reviews.value = await fetchReviews(selectedPlace.value.id);
    resetReviewForm();
    go("review");
  } catch (e) {
    alert(e.message || (isEdit ? "리뷰 수정에 실패했습니다." : "리뷰 작성에 실패했습니다."));
  }
}

/* =========================
   지도 검색 기능
   (이름 매칭 우선 -> 메뉴 매칭. 백엔드 /places/search)
========================= */

async function submitSearch() {
  const q = mapSearchQuery.value.trim();

  if (!q) {
    // 검색어 비우고 엔터 = 초기 상태 복귀
    return loadInitial();
  }

  const { matchType, center, bakeries: list } = await searchPlaces(q);

  bakeries.value = list;
  mapCenter.value = center;

  if (matchType === "none") {
    selectedPlace.value = null; // "조건에 맞는 빵집이 없어요" 표시됨
    return;
  }

  // name: 연관도 1위 / menu: 백엔드가 랜덤 선정한 1곳
  selectedPlace.value =
    matchType === "none"
      ? null
      : (list.find((b) => b.id === center?.placeId) ?? list[0]);
}

/* =========================
   지도 필터 기능
========================= */

async function applyFilters() {
  filterOpen.value = false;
  chatbotPlaces.value = [];

  const { center, bakeries: list } = await fetchPlacesByDistrict(
    selectedDistrict.value,
    selectedBakeryType.value,
  );

  bakeries.value = list; // 해당 구의 모든 빵집
  mapCenter.value = center; // 구 평균점 + ZOOM_DISTRICT → 줌아웃
  selectedPlace.value = list.find((b) => b.id === center?.placeId) ?? list[0] ?? null;

  // ❌ 삭제 — center watcher가 이미 panTo 해줌
  // await nextTick();
  // bakeryMapRef.value?.fitToMarkers();
}

async function resetFilters() {
  selectedDistrict.value = "전체";
  selectedBakeryType.value = "전체";
  chatbotPlaces.value = [];

  await loadInitial();
  filterOpen.value = false;

  // ❌ 삭제 — center watcher가 이미 panTo 해줌
  // await nextTick();
  // bakeryMapRef.value?.fitToMarkers();
}

/* =========================
   현재 위치 기능
========================= */

function requestLocation() {
  if (!navigator.geolocation) {
    locationMessage.value = "현재 브라우저에서는 위치 기능을 지원하지 않아요.";

    return;
  }

  locationLoading.value = true;
  locationMessage.value = "";

  navigator.geolocation.getCurrentPosition(
    (position) => {
      const latitude = position.coords.latitude;
      const longitude = position.coords.longitude;

      locationLoading.value = false;
      locationMessage.value = "현재 위치로 이동했어요.";

      // 실제 지도 카메라를 현재 위치로 부드럽게 이동
      bakeryMapRef.value?.moveTo(latitude, longitude);
    },
    (error) => {
      locationLoading.value = false;

      if (error.code === error.PERMISSION_DENIED) {
        locationMessage.value = "위치 권한이 거부되었어요.";
      } else if (error.code === error.POSITION_UNAVAILABLE) {
        locationMessage.value = "현재 위치를 확인할 수 없어요.";
      } else if (error.code === error.TIMEOUT) {
        locationMessage.value = "위치 확인 시간이 초과되었어요.";
      } else {
        locationMessage.value = "위치를 불러오는 중 문제가 발생했어요.";
      }
    },
    {
      enableHighAccuracy: true,
      timeout: 10000,
      maximumAge: 60000,
    },
  );
}

/* =========================
   커뮤니티 목록 기능
========================= */

function selectCategory(category) {
  activeCategory.value = category;
  currentPage.value = 1;
  loadPosts();
}

function searchPosts() {
  currentPage.value = 1;
  loadPosts();
}

function changePage(pageNumber) {
  if (pageNumber < 1 || pageNumber > totalPages.value) {
    return;
  }

  currentPage.value = pageNumber;
  loadPosts();
}

/* =========================
   게시글 상세 기능 (서버 연동)
========================= */

async function openPost(post) {
  selectedPost.value = post;  // 목록 데이터로 우선 표시
  postLiked.value = false;
  page.value = "postDetail";

  window.scrollTo({
    top: 0,
    behavior: "smooth",
  });

  try {
    // 서버 상세 조회 (서버가 조회수 +1 처리) + 댓글 로드
    selectedPost.value = await postApi.fetchPost(post.id);
    await loadComments(post.id);
  } catch (e) {
    console.error("게시글 상세 불러오기 실패:", e);
  }
}

function returnToCommunity() {
  page.value = "community";
  selectedPost.value = null;

  window.scrollTo({
    top: 0,
    behavior: "smooth",
  });
}

async function togglePostLike() {
  if (!selectedPost.value) {
    return;
  }

  // 서버에 취소(unlike) API가 없으므로 세션당 1회만 반영
  if (postLiked.value) {
    return;
  }

  try {
    selectedPost.value = await postApi.likePost(selectedPost.value.id);
    postLiked.value = true;
  } catch (e) {
    alert(e.message || "좋아요에 실패했습니다.");
  }
}

/* "수정" 클릭 -> 기존 값 채워서 작성 폼을 수정 모드로 열기 */
function editPost() {
  if (!selectedPost.value) {
    return;
  }

  editingPost.value = selectedPost.value;
  postTitle.value = selectedPost.value.title;
  postCategory.value = selectedPost.value.category;
  postContent.value = selectedPost.value.content;
  postPassword.value = "";  // 본인 확인용으로 다시 입력받음
  page.value = "postWrite";

  window.scrollTo({
    top: 0,
    behavior: "smooth",
  });
}

async function deletePost() {
  if (!selectedPost.value) {
    return;
  }

  const password = prompt("작성 시 입력한 비밀번호를 입력해주세요.");
  if (!password) {
    return;
  }

  try {
    await postApi.deletePost(selectedPost.value.id, password);
  } catch (e) {
    alert(e.message || "게시글 삭제에 실패했습니다.");
    return;
  }

  selectedPost.value = null;
  page.value = "community";
  currentPage.value = 1;
  loadPosts();

  window.scrollTo({
    top: 0,
    behavior: "smooth",
  });
}

/* 게시글 폼 초기화 & 새 글쓰기 진입 */
function resetPostForm() {
  postTitle.value = "";
  postContent.value = "";
  postAuthor.value = "";
  postPassword.value = "";
  postCategory.value = "자유게시판";
  editingPost.value = null;
}

function startNewPost() {
  resetPostForm();
  go("postWrite");
}

/* 게시글 폼 제출 -> 새 작성 or 수정 */
async function submitPost() {
  const isEdit = editingPost.value !== null;

  if (!postTitle.value.trim() || !postContent.value.trim()
      || !postPassword.value || (!isEdit && !postAuthor.value.trim())) {
    alert("제목·내용·작성자명·비밀번호를 모두 입력해주세요.");
    return;
  }

  try {
    if (isEdit) {
      const updated = await postApi.updatePost(editingPost.value.id, {
        password: postPassword.value,
        title: postTitle.value,
        category: postCategory.value,
        content: postContent.value,
        thumbnail: editingPost.value.thumbnail,
      });
      selectedPost.value = updated;
      resetPostForm();
      page.value = "postDetail";
    } else {
      await postApi.createPost({
        authorName: postAuthor.value,
        password: postPassword.value,
        title: postTitle.value,
        category: postCategory.value,
        content: postContent.value,
        thumbnail: "🍞",
      });
      resetPostForm();
      currentPage.value = 1;
      activeCategory.value = "전체";
      page.value = "community";
    }
    loadPosts();
  } catch (e) {
    alert(e.message || (isEdit ? "게시글 수정에 실패했습니다." : "게시글 작성에 실패했습니다."));
  }
}

/* =========================
   댓글 기능
========================= */

async function submitComment() {
  const author =
    commentAuthor.value.trim();

  const password = commentPassword.value.trim();

  const content = commentContent.value.trim();

  if (!author || !password || !content) {
    alert("작성자명, 비밀번호, 댓글 내용을 모두 입력해주세요.");
    return;
  }

  if (!selectedPost.value) {
    return;
  }

  try {
    await postApi.createComment(selectedPost.value.id, {
      authorName: author,
      password,
      content,
    });
    // 서버 기준으로 목록·개수 갱신
    await loadComments(selectedPost.value.id);
    selectedPost.value.comments = selectedPostComments.value.length;

    commentAuthor.value = "";
    commentPassword.value = "";
    commentContent.value = "";
  } catch (e) {
    alert(e.message || "댓글 작성에 실패했습니다.");
  }
}

async function deleteComment(comment) {
  const inputPassword =
    window.prompt(
      "댓글 작성 시 입력한 비밀번호를 입력해주세요.",
    );

  if (!inputPassword) {
    return;
  }

  try {
    // 비밀번호 검증은 서버가 수행 (틀리면 403)
    await postApi.deleteComment(comment.id, inputPassword);
    await loadComments(selectedPost.value.id);
    selectedPost.value.comments = selectedPostComments.value.length;
  } catch (e) {
    alert(e.message || "댓글 삭제에 실패했습니다.");
  }
}

/* =========================
   게시글 카테고리
========================= */

function selectPostCategory(category) {
  postCategory.value = category;
  postCategoryOpen.value = false;
}

</script>

<template>
  <div class="app">
    <!-- 상단 헤더 -->
    <header class="header">
      <button class="brand" type="button" @click="go('home')">
        <img src="/logo.png" alt="꿈돌이" />

        <span>꿈돌이 빵지도</span>
      </button>

      <nav>
        <button
          type="button"
          :class="{
            active:
              page === 'home' ||
              page === 'map' ||
              page === 'review' ||
              page === 'reviewWrite',
          }"
          @click="go('home')"
        >
          메인
        </button>

        <button
          type="button"
          :class="{
            active:
              page === 'community' ||
              page === 'postDetail' ||
              page === 'postWrite',
          }"
          @click="go('community')"
        >
          커뮤니티
        </button>
      </nav>
    </header>

    <!-- =========================
         메인 화면
    ========================== -->

    <main v-if="page === 'home'" class="snap-container">
      <section class="hero snap-section">
        <div class="hero-inner">
          <div class="hero-copy">
            <span class="eyebrow"> 대전의 달콤한 발견 </span>

            <h1>
              꿈돌이<br />
              <strong>빵지도</strong>
            </h1>

            <p>대전의 빵집을 지도에서 찾고, 리뷰도 남기고, 이야기도 나눠요!</p>

            <button class="btn primary" type="button" @click="scrollMap">
              지도로 시작하기
            </button>
          </div>

          <div class="hero-character">
            <div class="glow"></div>

            <img src="/mascot.png" alt="빵 모자를 쓴 꿈돌이" />
          </div>
        </div>

        <button
          class="scroll"
          type="button"
          aria-label="지도 소개 화면으로 이동"
          @click="scrollMap"
        >
          ⌵
        </button>
      </section>

      <section id="map-snap" class="snap-section home-map">
        <div class="home-map-inner">
          <div class="home-map-copy">
            <span class="eyebrow"> 빵집 탐험 시작 </span>

            <h2>
              지도와 챗봇으로<br />
              딱 맞는 빵집 찾기
            </h2>

            <p>지도 핀을 누르면 매장 정보와 리뷰를 확인할 수 있어요.</p>

            <button class="btn primary" type="button" @click="go('map')">
              지도 전체 화면 보기
            </button>
          </div>

          <div class="preview card">
            <div class="fake-map">
              <span class="map-road road-one"></span>
              <span class="map-road road-two"></span>
              <span class="map-road road-three"></span>
              <span class="map-river"></span>
              <span class="map-park park-one"></span>
              <span class="map-park park-two"></span>

              <span class="pin p1"> 🥐 </span>

              <span class="pin p2"> 🍞 </span>

              <span class="pin p3"> 🥖 </span>
            </div>

            <div class="mini-chat">
              <strong> 꿈돌이 챗봇 </strong>

              <p>“평점 높은 소금빵 맛집 알려줘!”</p>
            </div>
          </div>
        </div>
      </section>
    </main>

    
    <!-- =========================
         지도 화면
         필터링과 동시에 진행할 때 문제가 될 수 있으므로 반드시 액션으로 enter
    ========================== -->

    <main v-else-if="page === 'map'" class="page container map-page">
      <div class="page-head">
        <div>
          <span class="eyebrow"> 대전 빵집 탐험 </span>

          <h2>빵지도와 꿈돌이 챗봇</h2>
        </div>

        <p>지도 핀을 클릭하거나 챗봇에게 원하는 빵집을 물어보세요.</p>
      </div>

      <div
        class="map-grid"
        :class="{
          'chat-is-open': chatOpen,
        }"
      >
        <section class="map card">
          <div class="toolbar">
            <input
              v-model="mapSearchQuery"
              type="search"
              aria-label="빵집 검색"
              placeholder="빵집 이름이나 메뉴를 검색해보세요"
              @keyup.enter="submitSearch"
            />

            <div class="filter-wrapper">
              <button
                class="filter-toggle"
                type="button"
                :class="{
                  active: filterOpen || activeFilterCount > 0,
                }"
                :aria-expanded="filterOpen"
                @click="filterOpen = !filterOpen"
              >
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M4 6h16"></path>
                  <path d="M7 12h10"></path>
                  <path d="M10 18h4"></path>
                </svg>

                <span>필터</span>

                <strong v-if="activeFilterCount > 0">
                  {{ activeFilterCount }}
                </strong>
              </button>

              <div v-if="filterOpen" class="filter-panel">
                <div class="filter-panel-head">
                  <div>
                    <strong> 빵집 필터 </strong>

                    <p>원하는 지역과 베이커리 종류를 선택하세요.</p>
                  </div>

                  <button
                    class="filter-close"
                    type="button"
                    aria-label="필터 닫기"
                    @click="filterOpen = false"
                  >
                    ×
                  </button>
                </div>

                <section class="filter-section">
                  <div class="filter-label">
                    <span> 대전 구역 </span>

                    <button type="button" @click="selectedDistrict = '전체'">
                      선택 해제
                    </button>
                  </div>

                  <div class="filter-options">
                    <button
                      v-for="district in districts"
                      :key="district"
                      type="button"
                      :class="{
                        selected: selectedDistrict === district,
                      }"
                      @click="selectedDistrict = district"
                    >
                      {{ district }}
                    </button>
                  </div>
                </section>

                <section class="filter-section">
                  <div class="filter-label">
                    <span> 베이커리 종류 </span>

                    <button type="button" @click="selectedBakeryType = '전체'">
                      선택 해제
                    </button>
                  </div>

                  <div class="filter-options">
                    <button
                      v-for="type in bakeryTypes"
                      :key="type"
                      type="button"
                      :class="{
                        selected: selectedBakeryType === type,
                      }"
                      @click="selectedBakeryType = type"
                    >
                      {{ type }}
                    </button>
                  </div>
                </section>

                <div class="filter-summary">
                  <span>
                    지역

                    <strong>
                      {{ selectedDistrict }}
                    </strong>
                  </span>

                  <span>
                    종류

                    <strong>
                      {{ selectedBakeryType }}
                    </strong>
                  </span>
                </div>

                <div class="filter-actions">
                  <button
                    class="filter-reset"
                    type="button"
                    @click="resetFilters"
                  >
                    초기화
                  </button>

                  <button
                    class="filter-apply"
                    type="button"
                    @click="applyFilters"
                  >
                    결과 보기
                  </button>
                </div>
              </div>
            </div>
          </div>

          <div class="map-surface">
            <!-- 실제 네이버 지도 (Web Dynamic Map) -->
            <BakeryMap
              ref="bakeryMapRef"
              :bakeries="displayedBakeries"
              :center="mapCenter"
              :selected-id="selectedPlace?.id"
              @select="selectBakery"
            />

            <div
              v-if="displayedBakeries.length === 0"
              class="map-empty"
            >
              <strong>조건에 맞는 빵집이 없어요.</strong>

              <p>검색어나 필터 조건을 바꿔보세요.</p>
            </div>

            <div
              v-if="
                selectedPlace &&
                displayedBakeries.some(
                  (bakery) => bakery.id === selectedPlace.id,
                )
              "
              class="place-pop card"
            >
              <strong>
                {{ selectedPlace.name }}
              </strong>

              <span>
                ★
                {{ selectedPlace.rating }}
                ({{ selectedPlace.reviewCount }})
              </span>

              <p>
                {{ selectedPlace.address }}
              </p>

              <button
                class="btn small"
                type="button"
                @click="openBakeryReview(selectedPlace)"
              >
                상세보기
              </button>
            </div>

            <div v-if="locationMessage" class="location-message">
              {{ locationMessage }}
            </div>

            <button
              class="location-button"
              type="button"
              :disabled="locationLoading"
              aria-label="내 위치로 이동"
              @click="requestLocation"
            >
              <span v-if="locationLoading" class="location-spinner"></span>

              <svg v-else viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="12" cy="12" r="3"></circle>

                <circle cx="12" cy="12" r="7"></circle>

                <path d="M12 2v3"></path>
                <path d="M12 19v3"></path>
                <path d="M2 12h3"></path>
                <path d="M19 12h3"></path>
              </svg>
            </button>
          </div>
        </section>

        <ChatbotPanel
          v-if="chatOpen"
          :district="selectedDistrict"
          :bakery-type="selectedBakeryType"
          @close="chatOpen = false"
          @recommend-places="handleChatbotPlaces"
          @reset-recommendations="resetChatbotPlaces"
        />
      </div>

      <button
        v-if="!chatOpen"
        class="chat-floating-button"
        type="button"
        aria-label="꿈돌이 챗봇 열기"
        @click="chatOpen = true"
      >
        <img src="/logo.png" alt="" />

        <span> 꿈돌이에게 물어보기 </span>
      </button>
    </main>

    <!-- =========================
         빵집 리뷰 상세
    ========================== -->

    <main v-else-if="page === 'review'" class="page container detail-layout">
      <section>
        <button class="text-btn" type="button" @click="go('map')">
          ← 지도 보기
        </button>

        <div class="place-head">
          <div class="bakery-photo">BAKERY</div>

          <div>
            <span class="chip">
              빵집 ·
              {{ selectedPlace.district }}
            </span>

            <h2>
              {{ selectedPlace.name }}
            </h2>

            <div class="big-rating">
              ★
              {{ selectedPlace.rating }}

              <small> ({{ selectedPlace.reviewCount }}) </small>
            </div>

            <p>
              {{ selectedPlace.address }}
              · 매일 08:00~22:00
            </p>
          </div>
        </div>

        <div class="tabs">
          <button type="button">정보</button>

          <button type="button">메뉴</button>

          <button
            type="button"
            class="active"
          >
            리뷰 ({{ reviewStats.count }})
          </button>
        </div>

        <div class="score-card card">
          <div class="score">
            <small> 전체 평점 </small>

            <strong>{{ reviewStats.average.toFixed(1) }}</strong>
            <span>★★★★★</span>
          </div>

          <div class="bars">
            <div
              v-for="
                (value, index) in reviewStats.percents
              "
              :key="index"
            >
              <span>
                {{ 5 - index }}점
              </span>

              <i>
                <b
                  :style="{
                    width: `${value}%`,
                  }"
                ></b>
              </i>

              <em> {{ value }}% </em>
            </div>
          </div>
        </div>

        <div class="review-list card">
          <p
            v-if="reviews.length === 0"
            class="review-empty"
          >
            아직 리뷰가 없어요. 첫 리뷰를 남겨보세요!
          </p>

          <article
            v-for="
              review in reviews
            "
            :key="review.id"
          >
            <div class="avatar">
              {{ review.authorName[0] }}
            </div>

            <div>
              <strong>
                {{ review.authorName }}
              </strong>

              <div class="stars">
                {{ "★".repeat(review.rating) }}
              </div>

              <p>
                {{ review.content }}
              </p>
            </div>

            <time>
              {{ review.createdAt?.slice(0, 10) }}
            </time>

            <div class="review-actions">
              <button
                type="button"
                @click="startEditReview(review)"
              >
                수정
              </button>

              <button
                type="button"
                @click="removeReview(review)"
              >
                삭제
              </button>
            </div>
          </article>
        </div>
      </section>

      <aside class="side-card card">
        <img src="/mascot.png" alt="꿈돌이" />

        <h3>이 빵집은 어땠나요?</h3>

        <p>나만의 별점과 솔직한 후기를 남겨주세요.</p>

        <button
          class="btn primary"
          type="button"
          @click="startNewReview()"
        >
          리뷰 작성하기
        </button>
      </aside>
    </main>

    <!-- =========================
         리뷰 작성
    ========================== -->

    <main v-else-if="page === 'reviewWrite'" class="page container narrow">
      <button class="text-btn" type="button" @click="go('review')">
        ← 리뷰로 돌아가기
      </button>

      <form
        class="form-card card"
        @submit.prevent="submitReview"
      >
        <h2>{{ editingReview ? "리뷰 수정" : "리뷰 작성" }}</h2>

        <div class="place-mini">
          <div class="bakery-mini">빵집</div>

          <div>
            <strong>
              {{ selectedPlace.name }}
            </strong>

            <p>
              {{ selectedPlace.address }}
            </p>
          </div>
        </div>

        <template v-if="!editingReview">
          <label for="review-author">
            작성자
          </label>

          <input
            id="review-author"
            v-model="reviewAuthor"
            type="text"
            maxlength="20"
            placeholder="닉네임 (최대 20자)"
          >
        </template>

        <label>별점</label>

        <div class="star-picker">
          <button
            v-for="number in 5"
            :key="number"
            type="button"
            :class="{
              on: number <= rating,
            }"
            @click="rating = number"
          >
            ★
          </button>
        </div>

        <label for="review-content"> 리뷰 내용 </label>

        <textarea
          id="review-content"
          v-model="reviewContent"
          placeholder="이 빵집에 대한 솔직한 리뷰를 남겨주세요!"
        ></textarea>

        <label for="review-password"> 수정용 비밀번호 </label>

        <input
          id="review-password"
          v-model="reviewPassword"
          type="password"
          placeholder="수정·삭제 시 사용할 비밀번호"
        />

        <button
          class="btn primary full"
          type="submit"
        >
          {{ editingReview ? "수정 완료" : "작성 완료" }}
        </button>

        <img
          class="corner-mascot"
          src="/mascot.png"
          alt=""
        >
      </form>
    </main>

    <!-- =========================
         커뮤니티 목록
    ========================== -->

    <main v-else-if="page === 'community'" class="page container community">
      <div class="page-head">
        <div>
          <span class="eyebrow"> 함께 나누는 대전 빵 이야기 </span>

          <h2>커뮤니티</h2>
        </div>

        <button
          class="btn primary"
          type="button"
          @click="startNewPost()"
        >
          글쓰기
        </button>
      </div>

      <form class="search" @submit.prevent="searchPosts">
        <input v-model="query" type="search" placeholder="게시글 검색" />

        <button type="submit">검색</button>
      </form>

      <div class="chips">
        <button
          v-for="category in categories"
          :key="category"
          type="button"
          :class="{
            active: activeCategory === category,
          }"
          @click="selectCategory(category)"
        >
          {{ category }}
        </button>
      </div>

      <div class="post-list card">
        <article
          v-for="post in paginatedPosts"
          :key="post.id"
          class="post-item"
          tabindex="0"
          @click="openPost(post)"
          @keydown.enter="openPost(post)"
        >
          <div>
            <span>
              {{ post.category }}
              ·
              {{ post.author }}
            </span>

            <h3>
              {{ post.title }}
            </h3>
          </div>

          <time>
            {{ post.date }}
          </time>

          <div class="post-stats">
            <span> ❤️ {{ post.likes }} </span>

            <span> 💬 {{ post.comments }} </span>

            <span> 👁️ {{ post.views }} </span>
          </div>

          <div class="thumb">
            {{ post.thumbnail }}
          </div>
        </article>

        <div v-if="paginatedPosts.length === 0" class="post-empty">
          <strong> 검색 결과가 없어요. </strong>

          <p>다른 검색어나 카테고리를 선택해보세요.</p>
        </div>
      </div>

      <div v-if="totalPages > 1" class="pagination">
        <button
          type="button"
          aria-label="이전 페이지"
          :disabled="currentPage === 1"
          @click="changePage(currentPage - 1)"
        >
          ‹
        </button>

        <button
          v-for="pageNumber in totalPages"
          :key="pageNumber"
          type="button"
          :class="{
            active: currentPage === pageNumber,
          }"
          @click="changePage(pageNumber)"
        >
          {{ pageNumber }}
        </button>

        <button
          type="button"
          aria-label="다음 페이지"
          :disabled="currentPage === totalPages"
          @click="changePage(currentPage + 1)"
        >
          ›
        </button>
      </div>

      <img class="community-mascot" src="/mascot.png" alt="" />
    </main>

    <!-- =========================
         커뮤니티 게시글 상세
    ========================== -->

    <main
      v-else-if="page === 'postDetail' && selectedPost"
      class="page container post-detail-page"
    >
      <button class="text-btn" type="button" @click="returnToCommunity">
        ← 커뮤니티로 돌아가기
      </button>

      <article class="post-detail-card card">
        <header class="post-detail-head">
          <div>
            <span class="post-category">
              {{ selectedPost.category }}
            </span>

            <h2>
              {{ selectedPost.title }}
            </h2>

            <div class="post-detail-meta">
              <span>
                작성자
                {{ selectedPost.author }}
              </span>

              <span>
                {{ selectedPost.date }}
              </span>

              <span>
                조회
                {{ selectedPost.views }}
              </span>

              <span>
                댓글
                {{ selectedPost.comments }}
              </span>
            </div>
          </div>

          <div class="post-detail-actions">
            <button type="button" @click="editPost">수정</button>

            <button class="danger" type="button" @click="deletePost">
              삭제
            </button>
          </div>
        </header>

        <div class="post-detail-body">
          <div class="post-detail-image">
            <span>
              {{ selectedPost.thumbnail }}
            </span>
          </div>

          <p>
            {{ selectedPost.content }}
          </p>
        </div>

        <footer class="post-detail-footer">
          <button
            class="post-like-button"
            :class="{ active: postLiked }"
            type="button"
            @click="togglePostLike"
          >
            {{
              postLiked
                ? `♥ 좋아요 ${selectedPost.likes}`
                : `♡ 좋아요 ${selectedPost.likes}`
            }}
          </button>

          <button
            class="post-list-button"
            type="button"
            @click="returnToCommunity"
          >
            목록으로
          </button>
        </footer>
      </article>

      <section class="comment-section">
        <div class="comment-section-head">
          <h3>
            댓글

            <span>
              {{ selectedPostComments.length }}
            </span>
          </h3>
        </div>

        <div class="comment-list card">
          <article
            v-for="comment in selectedPostComments"
            :key="comment.id"
            class="comment-item"
          >
            <div class="comment-avatar">
              {{ comment.author.charAt(0) }}
            </div>

            <div class="comment-content">
              <div class="comment-meta">
                <strong>
                  {{ comment.author }}
                </strong>

                <time>
                  {{ comment.date }}
                </time>
              </div>

              <p>
                {{ comment.content }}
              </p>
            </div>

            <button
              class="comment-delete"
              type="button"
              aria-label="댓글 삭제"
              @click="deleteComment(comment)"
            >
              ×
            </button>
          </article>

          <div v-if="selectedPostComments.length === 0" class="comment-empty">
            아직 댓글이 없어요. 첫 댓글을 남겨보세요!
          </div>
        </div>

        <form class="comment-form card" @submit.prevent="submitComment">
          <h3>댓글 작성</h3>

          <div class="comment-form-row">
            <div>
              <label for="comment-author"> 작성자명 </label>

              <input
                id="comment-author"
                v-model="commentAuthor"
                type="text"
                placeholder="닉네임"
              />
            </div>

            <div>
              <label for="comment-password"> 비밀번호 </label>

              <input
                id="comment-password"
                v-model="commentPassword"
                type="password"
                placeholder="삭제용 비밀번호"
              />
            </div>
          </div>

          <label for="comment-content"> 댓글 내용 </label>

          <textarea
            id="comment-content"
            v-model="commentContent"
            placeholder="댓글을 입력하세요."
          ></textarea>

          <button class="btn primary comment-submit" type="submit">
            댓글 등록
          </button>
        </form>
      </section>

      <aside class="post-detail-mascot">
        <img src="/logo.png" alt="꿈돌이" />

        <div>
          <strong> 대전 빵 이야기를 나눠요! </strong>

          <p>서로를 배려하는 댓글을 남겨주세요.</p>
        </div>
      </aside>
    </main>

    <!-- =========================
         게시글 작성
    ========================== -->

    <main v-else-if="page === 'postWrite'" class="page container narrow">
      <button class="text-btn" type="button" @click="go('community')">
        ← 커뮤니티로 돌아가기
      </button>

      <form
        class="form-card card"
        @submit.prevent="submitPost"
      >
        <h2>{{ editingPost ? "게시글 수정" : "게시글 작성" }}</h2>

        <div class="two">
          <div>
            <label for="post-title"> 제목 </label>

            <input
              id="post-title"
              v-model="postTitle"
              type="text"
              placeholder="제목을 입력하세요"
            />
          </div>

          <div>
            <label for="post-category"> 카테고리 </label>

            <div class="custom-select">
              <button
                id="post-category"
                class="custom-select-trigger"
                type="button"
                :class="{
                  open: postCategoryOpen,
                }"
                :aria-expanded="postCategoryOpen"
                @click="postCategoryOpen = !postCategoryOpen"
              >
                <span>
                  {{ postCategory }}
                </span>

                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="m7 10 5 5 5-5"></path>
                </svg>
              </button>

              <div v-if="postCategoryOpen" class="custom-select-menu">
                <button
                  v-for="category in postCategories"
                  :key="category"
                  type="button"
                  :class="{
                    selected: postCategory === category,
                  }"
                  @click="selectPostCategory(category)"
                >
                  <span>
                    {{ category }}
                  </span>

                  <svg
                    v-if="postCategory === category"
                    viewBox="0 0 24 24"
                    aria-hidden="true"
                  >
                    <path d="m5 12 4 4L19 6"></path>
                  </svg>
                </button>
              </div>
            </div>
          </div>
        </div>

        <label for="post-content"> 내용 </label>

        <textarea
          id="post-content"
          v-model="postContent"
          placeholder="내용을 입력하세요"
        ></textarea>

        <div class="two">
          <div>
            <label for="post-password">
              {{ editingPost ? "비밀번호 확인" : "수정용 비밀번호" }}
            </label>

            <input
              id="post-password"
              v-model="postPassword"
              type="password"
              :placeholder="editingPost ? '작성 시 입력한 비밀번호' : '수정·삭제용 비밀번호'"
            >
          </div>

          <div v-if="!editingPost">
            <label for="post-author">
              작성자명
            </label>

            <input
              id="post-author"
              v-model="postAuthor"
              type="text"
              maxlength="20"
              placeholder="익명 닉네임"
            >
          </div>
        </div>

        <label> 사진 첨부 (선택) </label>

        <div class="uploads">
          <button type="button">＋</button>

          <button type="button">＋</button>

          <button type="button">＋</button>
        </div>

        <button
          class="btn primary submit"
          type="submit"
        >
          {{ editingPost ? "수정 완료" : "작성 완료" }}
        </button>

        <img class="corner-mascot" src="/mascot.png" alt="" />
      </form>
    </main>

    
    <!-- =========================
         음악 플레이어
    ========================== -->

    <MusicPlayer />
  </div>
</template>