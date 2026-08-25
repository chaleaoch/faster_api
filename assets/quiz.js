(function () {
  function render(root, items) {
    root.innerHTML = "";
    let remaining = items.length;
    let correct = 0;

    const score = document.createElement("p");
    score.className = "score";

    items.forEach((item, index) => {
      const box = document.createElement("section");
      box.className = "quiz-item";
      const title = document.createElement("h3");
      title.textContent = index + 1 + ". " + item.q;
      box.appendChild(title);

      const feedback = document.createElement("div");
      feedback.className = "feedback";

      item.choices.forEach((choice, choiceIndex) => {
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = choice;
        button.addEventListener("click", function () {
          if (box.dataset.done) return;
          box.dataset.done = "1";
          remaining -= 1;
          const ok = choiceIndex === item.answer;
          if (ok) correct += 1;
          button.classList.add(ok ? "correct" : "wrong");
          Array.from(box.querySelectorAll("button")).forEach((b) => {
            b.disabled = true;
            if (Number(b.dataset.index) === item.answer) b.classList.add("correct");
          });
          feedback.textContent = ok ? item.ok : item.bad;
          if (remaining === 0) {
            score.textContent = "答对 " + correct + " / " + items.length + "。错的那几题，把 import 再看一遍即可。";
          }
        });
        button.dataset.index = String(choiceIndex);
        box.appendChild(button);
      });

      box.appendChild(feedback);
      root.appendChild(box);
    });

    root.appendChild(score);
  }

  document.querySelectorAll("[data-quiz]").forEach((el) => {
    const src = el.getAttribute("data-quiz");
    const node = document.getElementById(src);
    if (!node) return;
    render(el, JSON.parse(node.textContent));
  });
})();
