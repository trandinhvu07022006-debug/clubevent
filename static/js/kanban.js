(function () {
  "use strict";

  const board = document.getElementById("kanban-board");
  if (!board || !window.fetch) return;
  const notice = document.getElementById("kanban-status");
  const progress = document.getElementById("kanban-progress");
  const count = document.getElementById("kanban-count");
  const percent = document.getElementById("kanban-percent");
  const overdue = document.getElementById("kanban-overdue");
  const columns = new Map([...board.querySelectorAll("[data-kanban-column]")]
    .map(column => [column.dataset.kanbanColumn, column]));
  const classes = { TODO: "task-todo", DOING: "task-doing", DONE: "task-done" };
  let dragging;
  let saving = false;

  function updateProgress(counts) {
    if (!counts) return;
    count.textContent = `Hoàn thành ${counts.done}/${counts.total} công việc`;
    percent.textContent = `${counts.percent}%`;
    progress.setAttribute("aria-valuenow", counts.percent);
    const bar = progress.firstElementChild;
    bar.style.width = `${counts.percent}%`;
    bar.classList.toggle("bg-success", counts.percent === 100);
    bar.classList.toggle("bg-primary", counts.percent !== 100);
    overdue.textContent = `${counts.overdue} việc quá hạn`;
    overdue.hidden = !counts.overdue;
  }

  async function move(card, destination, restoreFocus) {
    const form = card.querySelector("[data-kanban-move]");
    const select = form.elements.status;
    const submit = form.querySelector("button[type=submit]");
    if (saving || card.dataset.taskStatus === destination) {
      select.value = card.dataset.taskStatus;
      return;
    }
    saving = true;
    const data = new FormData(form);
    data.set("status", destination);
    notice.textContent = "Đang lưu công việc…";
    card.setAttribute("aria-busy", "true");
    select.disabled = submit.disabled = true;

    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { Accept: "application/json" },
        body: data,
        credentials: "same-origin",
        redirect: "error",
      });
      const result = await response.json();
      const column = columns.get(result.status);
      if (!response.ok || !column) throw new Error(response.ok ? "" : result.error);
      card.dataset.taskStatus = result.status;
      card.classList.remove("task-todo", "task-doing", "task-done", "task-overdue");
      card.classList.add(result.is_overdue ? "task-overdue" : classes[result.status]);
      const badge = card.querySelector("[data-task-overdue]");
      if (badge) badge.hidden = !result.is_overdue;
      card.querySelector("[data-kanban-delete]").hidden = result.status === "DONE";
      const order = result.column_order.map(String);
      const after = new Set(order.slice(order.indexOf(card.dataset.taskId) + 1));
      const next = [...column.children].find(child => after.has(child.dataset.taskId));
      column.insertBefore(card, next || null);
      updateProgress(result.counts);
      notice.textContent = result.message;
      window.KMGInteraction?.feedback(card, "success");
      window.KMGSound?.play(result.status === "DONE" ? "task_complete" : "drop");
    } catch (error) {
      notice.textContent = navigator.onLine
        ? (error.message && error instanceof Error && error.name !== "TypeError" && error.name !== "SyntaxError"
          ? error.message : "Chưa nhận được xác nhận lưu. Tải lại bảng để kiểm tra trạng thái.")
        : "Bạn đang ngoại tuyến. Thử lại khi có kết nối.";
      window.KMGInteraction?.feedback(notice, "error");
      window.KMGSound?.play("error");
    } finally {
      saving = false;
      select.disabled = submit.disabled = false;
      select.value = card.dataset.taskStatus;
      card.removeAttribute("aria-busy");
      if (restoreFocus) select.focus();
    }
  }

  board.addEventListener("submit", event => {
    const form = event.target.closest("[data-kanban-move]");
    if (!form) return;
    event.preventDefault();
    move(form.closest("[data-task-status]"), form.elements.status.value, true);
  });

  for (const card of board.querySelectorAll("[data-task-status]")) card.draggable = true;
  board.addEventListener("dragstart", event => {
    const card = event.target.closest("[data-task-status]");
    if (!card || saving || event.target !== card) {
      if (card) event.preventDefault();
      return;
    }
    dragging = card;
    card.classList.add("is-dragging");
    event.dataTransfer.setData("text/plain", "");
    event.dataTransfer.effectAllowed = "move";
    window.KMGSound?.play("drag_start");
  });
  function clearTarget() {
    for (const column of columns.values()) column.classList.remove("is-target");
  }
  board.addEventListener("dragover", event => {
    const column = event.target.closest("[data-kanban-column]");
    if (!dragging || !column) return;
    event.preventDefault();
    clearTarget();
    column.classList.add("is-target");
    event.dataTransfer.dropEffect = "move";
  });
  board.addEventListener("dragleave", event => {
    const column = event.target.closest("[data-kanban-column]");
    if (column && !column.contains(event.relatedTarget)) column.classList.remove("is-target");
  });
  board.addEventListener("drop", event => {
    const column = event.target.closest("[data-kanban-column]");
    if (!dragging || !column) return;
    event.preventDefault();
    move(dragging, column.dataset.kanbanColumn, false);
    clearTarget();
  });
  board.addEventListener("dragend", () => {
    dragging?.classList.remove("is-dragging");
    dragging = undefined;
    clearTarget();
  });
})();
