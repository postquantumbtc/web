"use strict";

const donationStatus = document.getElementById("donation-status");

for (const row of document.querySelectorAll(".donation-row")) {
  const button = row.querySelector("button");
  const address = row.querySelector("code");
  const network = row.querySelector("h3").textContent;
  let resetLabel;

  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(address.textContent);
      button.textContent = "Copied";
      donationStatus.textContent = network + " address copied.";
    } catch {
      window.getSelection().selectAllChildren(address);
      button.textContent = "Selected";
      donationStatus.textContent = network + " address selected. Use your device’s Copy command.";
    }

    clearTimeout(resetLabel);
    resetLabel = setTimeout(() => { button.textContent = "Copy"; }, 2400);
  });
}
