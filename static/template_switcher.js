function selectTemplate(templateName){
    const preview = document.getElementById("resumePreview");

    preview.className = "";
    preview.classList.add(templateName);
}
