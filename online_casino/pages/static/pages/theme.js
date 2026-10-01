// Applies the saved felt color theme on every page load
document.addEventListener('DOMContentLoaded', function () {
    const savedFelt = localStorage.getItem('feltColor') || 'green';
    document.body.classList.add('felt-' + savedFelt);
});