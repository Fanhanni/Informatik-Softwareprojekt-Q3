// Applies the saved felt color theme on every page load
(function () {
    const savedFelt = localStorage.getItem('feltColor') || 'green';
    document.body.classList.add('felt-' + savedFelt);
})();