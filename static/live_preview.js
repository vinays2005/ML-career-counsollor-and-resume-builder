document.addEventListener("DOMContentLoaded", function() {

    const fullName = document.getElementById("fullName");
    const email = document.getElementById("email");
    const phone = document.getElementById("phone");
    const location = document.getElementById("location");

    if(fullName){
        fullName.addEventListener("input", function(){
            document.getElementById("previewName").innerText = this.value;
        });
    }

    if(email){
        email.addEventListener("input", function(){
            document.getElementById("previewEmail").innerText = this.value;
        });
    }

    if(phone){
        phone.addEventListener("input", function(){
            document.getElementById("previewPhone").innerText = this.value;
        });
    }

    if(location){
        location.addEventListener("input", function(){
            document.getElementById("previewLocation").innerText = this.value;
        });
    }

});
