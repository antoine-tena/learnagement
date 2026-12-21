// ==========================================
// INITIALISATION ET CONFIGURATION DE DHTMLX
// ==========================================

function updateGanttChart(tasksData) {
    const ganttContainer = document.getElementById('gantt-chart');

    if (!tasksData || tasksData.data.length === 0) {
        ganttContainer.innerHTML = `<p style='color: gray; padding: 20px;'>${tr('dependencies.no_data_found')}</p>`;
        ganttInitialized = false;
        return;
    }

    // ── Configuration (toujours avant init) ──────────────────────
    gantt.config.date_format = "%Y-%m-%d";
    gantt.config.readonly = true;
    gantt.config.scale_unit = "month";
    gantt.config.date_scale = "%M %Y";
    gantt.config.min_column_width = 70;

    gantt.config.columns = [{
        name: "text",
        label: tr('dependencies.module_details'),
        width: "200",
        tree: true,
        template: function(task) {
            if (task.is_group) {
                return `<strong style="color:#2c3e50; font-size:1.1em;">📁 ${escapeHtml(task.text)}</strong>`;
            }
            const code = task.code_module || "N/A";
            const duree = task.duree_h ? `${task.duree_h}h` : "";
            const typeBadge = task.type ? `<span class="badge-type">${escapeHtml(task.type)}</span>` : "";
            return `
                <div style="display: flex; align-items: center; gap: 8px;">
                    <strong>${escapeHtml(code)}</strong>
                    <span style="color: gray; font-size: 0.85em;">${escapeHtml(duree)}</span>
                    ${typeBadge}
                </div>`;
        }
    }];

    // La frise et ses info-bulles affichent `text` en HTML : un nom de module y reste du texte.
    gantt.templates.task_text = (start, end, task) => escapeHtml(task.text);

    // ── Init une seule fois ───────────────────────────────────────
    if (!ganttInitialized) {
        ganttContainer.innerHTML = ""; // on vide uniquement avant le premier init
        gantt.init("gantt-chart");
        const observer = new ResizeObserver(() => gantt.setSizes());
        observer.observe(ganttContainer);
        ganttInitialized = true;
    }

    // ── Toujours clearAll + parse pour rafraîchir ─────────────────
    gantt.clearAll();

    // ── Construction de l'arbre ───────────────────────────────────
    const treeData = [];
    const processedModules = new Set();

    tasksData.data.forEach(task => {
        const moduleCode = task.code_module;

        if (moduleCode && !processedModules.has(moduleCode)) {
            treeData.push({
                id: `group_${moduleCode}`,
                text: `${moduleCode} (${task.name || tr('dependencies.module')  })`,
                is_group: true,
                open: true,
                type: gantt.config.types.project
            });
            processedModules.add(moduleCode);
        }

        if (moduleCode) task.parent = `group_${moduleCode}`;
        treeData.push(task);
    });

    tasksData.data = treeData;
    gantt.parse(tasksData);
}
