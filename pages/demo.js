"use strict";

const sizeInput = document.querySelector("#size");
const sizeOutput = document.querySelector("#size-output");
const weightInput = document.querySelector("#weight");
const sample = document.querySelector("#sample");

sizeInput.addEventListener("input", () => {
  const size = `${sizeInput.value}px`;
  sample.style.fontSize = size;
  sizeOutput.value = size;
});

weightInput.addEventListener("change", () => {
  sample.style.fontWeight = weightInput.value;
});
