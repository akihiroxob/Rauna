"use strict";

const historyStorageKey = "rauna.milna.day-history.v1";

function loadDayHistory() {
  try {
    const rows = JSON.parse(localStorage.getItem(historyStorageKey) || "[]");
    return new Map(rows);
  } catch {
    return new Map();
  }
}

function saveDayHistory(rows) {
  try {
    localStorage.setItem(historyStorageKey, JSON.stringify([...rows]));
  } catch {
    // The in-memory history also works in browsers that block local-file storage.
  }
}

function projectHistory(rows, currentIndex, minute, continuity, scheduleFor) {
  const notes = [];
  const projects = new Map();
  const items = new Map();
  let activeWork = null;
  let activeFollowUp = null;
  let sequence = 0;
  for (const [index, row] of [...rows].sort(([a], [b]) => a - b)) {
    if (index > currentIndex) break;
    const through = index === currentIndex ? Math.min(row.through, minute) : row.through;
    const {routineId, events, notebook} = scheduleFor(row);
    for (const entry of notebook?.entries || []) {
      if (entry.minute_of_day <= through) notes.push({...entry, date: row.date, index});
    }
    const sessions = continuity.work_sessions[routineId] || {};
    for (const [position, event] of events.entries()) {
      const session = sessions[event.id];
      if (!session || event.minute_of_day > through) continue;

      let id = session.project_id;
      if (session.resume_unfinished) {
        const unfinished = [...projects.values()]
          .filter(project => project.completed < continuity.projects[project.id].stages.length)
          .sort((a, b) => b.last - a.last);
        id = unfinished[0]?.id || id;
      }
      const definition = continuity.projects[id];
      let project = projects.get(id);
      const until = events[position + 1].minute_of_day;
      if (project?.completed === definition.stages.length) {
        if (index === currentIndex && through < until) {
          activeWork = {name: definition.name, finished: true};
        }
        continue;
      }
      if (!project) {
        project = {id, completed: 0};
        projects.set(id, project);
      }
      project.last = sequence++;
      const stage = definition.stages[project.completed];
      if (until <= through) {
        project.completed++;
        if (project.completed === definition.stages.length) project.completedOn = index;
      } else if (index === currentIndex) {
        activeWork = {name: definition.name, stage, resumed: project.completed > 0};
      }
    }
    for (const rule of continuity.follow_ups) {
      const project = projects.get(rule.project_id);
      if (index !== project?.completedOn + rule.days_after_completion) continue;
      const position = events.findIndex(event => event.id === rule.at_event_id);
      if (position < 0 || events[position].minute_of_day > through) continue;
      items.set(rule.item.id, {...rule.item, place_id: rule.place_id});
      if (index === currentIndex && through < events[position + 1].minute_of_day) activeFollowUp = rule;
    }
  }
  return {notes, projects, activeWork, activeFollowUp, items};
}
