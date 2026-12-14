// клик по карточке партнера открывает форму редактирования
document.addEventListener("click", function (e) {
    const card = e.target.closest(".partner-card");
    // у менеджера data-href нет, карточка не кликается
    if (card && card.dataset.href && !e.target.closest("a")) {
        window.location = card.dataset.href;
    }
});

// после ошибки ставим курсор в первое поле с ошибкой
const errorField = document.querySelector(".field--error input, .field--error select");
if (errorField) {
    errorField.focus();
}

// поиск и фильтр без перезагрузки страницы
const searchForm = document.getElementById("search-form");
if (searchForm) {
    const list = document.getElementById("partner-list");
    const exportForm = document.getElementById("export-form");
    let timer = null;

    function updateList() {
        const params = new URLSearchParams(new FormData(searchForm));
        fetch("?" + params, {headers: {"X-Requested-With": "XMLHttpRequest"}})
            .then(r => r.text())
            .then(html => {
                list.innerHTML = html;
                history.replaceState(null, "", "?" + params);
            });
        // экспорт должен сохранять то же, что сейчас на экране
        if (exportForm) {
            exportForm.q.value = params.get("q");
            exportForm.type.value = params.get("type");
        }
    }

    searchForm.addEventListener("submit", function (e) {
        e.preventDefault();
        updateList();
    });
    searchForm.q.addEventListener("input", function () {
        clearTimeout(timer);
        timer = setTimeout(updateList, 300);
    });
    searchForm.type.addEventListener("change", updateList);
}
