// 토스 미니앱 전용: 웹(web/index.html)에는 없는 SDK 연결만 여기서 해요.
import { graniteEvent, closeView } from "@apps-in-toss/web-framework";

// 토스 내비게이션 바의 뒤로가기가 있으니 페이지 안의 '이전' 버튼은 숨겨요 (둘 다 보이면 검수 탈락).
document.documentElement.classList.add("in-toss");

// 뒤로가기: 2~4페이지면 이전 페이지로, 첫 페이지면 미니앱 종료.
graniteEvent.addEventListener("backEvent", {
  onEvent: () => {
    const handled = window.mfNav && window.mfNav.back();
    if (!handled) closeView();
  },
  onError: (e) => console.error(e),
});
