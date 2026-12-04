(function () {
    var btn = document.querySelector('.light-switch');
    if (!btn) return;
    var label = btn.querySelector('.light-label');
    btn.addEventListener('click', function () {
        var on = document.body.classList.toggle('lit');
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');
        label.textContent = on ? 'Turn off' : 'Turn on';
    });
})();
