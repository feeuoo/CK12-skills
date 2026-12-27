"use strict";
if(location.protocol==="file:"){
  document.querySelector("a[download]").href=URL.createObjectURL(
    new Blob([document.getElementById("agentText").value+"\n"],{type:"text/markdown;charset=utf-8"}));
}
document.getElementById("copyAgent").onclick=async()=>{
  const input=document.getElementById("agentText"),status=document.getElementById("copied");
  try{
    await navigator.clipboard.writeText(input.value);
    status.textContent="已复制。粘贴到对话开头，接着写你的问题。";
  }catch{
    input.focus();input.select();
    status.textContent="已选中指引，请用设备的复制功能。";
  }
};
