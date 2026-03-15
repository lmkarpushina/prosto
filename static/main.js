document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.profile-color[data-color]').forEach(function(el){
        var c = el.getAttribute('data-color') || '#cccccc';
        el.style.backgroundColor = c;
    });

    // clickable color circles on settings page
    document.querySelectorAll('.color-circle').forEach(function(c){
        c.addEventListener('click', function(){
            // remove selection
            document.querySelectorAll('.color-circle').forEach(ec => ec.classList.remove('color-selected'));
            c.classList.add('color-selected');
            // set hidden input value
            var hidden = document.querySelector('input[name="color"]');
            if(hidden) hidden.value = c.getAttribute('data-color');
        });
    });
});
