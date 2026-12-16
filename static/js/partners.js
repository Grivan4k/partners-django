// после ошибки ставим курсор в первое поле с ошибкой
const errorField = document.querySelector(".is-invalid");
if (errorField) {
    errorField.focus();
}

// нажатие на карточку партнера (кроме кнопок и ссылок в ней)
document.addEventListener("click", function (e) {
    const card = e.target.closest(".partner-card");
    if (card && card.dataset.href && !e.target.closest("a, button, .modal")) {
        window.location = card.dataset.href;
    }
});

// всплывающие уведомления Bootstrap
document.querySelectorAll(".toast").forEach(function (el) {
    bootstrap.Toast.getOrCreateInstance(el).show();
});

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
            exportForm.with_discount.value = params.get("with_discount") || "";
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
    searchForm.with_discount.addEventListener("change", updateList);
}
