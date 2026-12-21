// (12/19 추가) 답변 글을 읽기 쉽게 바꿔 주는 작은 코드
//  - **글자**      → 굵게
//  - '- ' '* ' 로 시작하는 줄 → 점 목록
//  - '1. ' 로 시작하는 줄     → 추천 항목 (살짝 강조)
//  - '#' 로 시작하는 줄       → 소제목
// 이 파일이 없어도 답변은 그대로 보입니다 (줄바꿈만 된 글).
function prettyAnswer() {
    var box = document.getElementById('result2');
    if (!box || box.textContent.trim() === '') return;

    var lines = box.textContent.trim().split('\n');
    var html = '';
    var inList = false;

    for (var i = 0; i < lines.length; i++) {
        var t = lines[i].trim();
        // 글자를 안전하게 바꾼 뒤(<, >, &) **굵게** 만 처리
        var safe = t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
                    .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
        var isBullet = /^[-*•]\s+/.test(t);

        if (isBullet && !inList) { html += '<ul>'; inList = true; }
        if (!isBullet && inList) { html += '</ul>'; inList = false; }

        if (isBullet)                html += '<li>' + safe.replace(/^[-*•]\s+/, '') + '</li>';
        else if (/^#+\s/.test(t))    html += '<h3>' + safe.replace(/^#+\s/, '') + '</h3>';
        else if (/^\d+[.)]\s/.test(t)) html += '<p class="pick">' + safe + '</p>';
        else if (t !== '')           html += '<p>' + safe + '</p>';
    }
    if (inList) html += '</ul>';

    box.innerHTML = html;
    box.classList.add('pretty');
}
prettyAnswer();
