// L'agenda de l'accueil. Les séances viennent de l'API par le proxy : la page ne connaît pas le
// lien de l'agenda, qui vaut un mot de passe.
const DAY_KEYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
const LINK_REFUSED_STATUS = 422;
const HTML_ENTITIES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

export function escapeHtml(text) {
    return String(text ?? '').replace(/[&<>"']/g, (character) => HTML_ENTITIES[character]);
}

export function toCalendarEvents(events) {
    return events.map((event, index) => ({
        id: String(index),
        calendarId: '1',
        title: event.title,
        category: 'time',
        start: new Date(event.start),
        end: new Date(event.end),
        body: event.description,
        location: event.location,
    }));
}

export function eventTemplate({ title, location, body }) {
    return `
        <div style="color: white;">
            <strong>${escapeHtml(title)}</strong><br/>
            ${location ? `📍 ${escapeHtml(location)}<br/>` : ''}
            ${body ? `<small>${escapeHtml(body)}</small>` : ''}
        </div>
    `;
}

/** Les séances, ou la clé du message à montrer quand l'agenda ne se lit pas. */
export async function loadEvents(eventsPath) {
    try {
        const response = await fetch(`/api.php?path=${encodeURIComponent(eventsPath)}`);
        if (response.ok) return { events: toCalendarEvents(await response.json()) };
        return { errorKey: response.status === LINK_REFUSED_STATUS ? 'calendar.link_refused' : 'calendar.unavailable' };
    } catch (error) {
        console.error("Lecture de l'agenda impossible :", error.name);
        return { errorKey: 'calendar.unavailable' };
    }
}

function createCalendar() {
    const dayNames = DAY_KEYS.map((day) => tr(`calendar.${day}`));
    return new tui.Calendar('#calendar', {
        // Sans cela, la bibliothèque signale chaque visite à Google Analytics.
        usageStatistics: false,
        defaultView: 'week',
        week: { startDayOfWeek: 1, dayNames, taskView: false, eventView: ['time'] },
        month: { startDayOfWeek: 1, dayNames },
        useFormPopup: false,
        useDetailPopup: true,
        template: { time: eventTemplate },
    });
}

function bindNavigation(calendar) {
    document.getElementById('nextbtn').addEventListener('click', () => calendar.next());
    document.getElementById('prevbtn').addEventListener('click', () => calendar.prev());
    document.getElementById('todaybtn').addEventListener('click', () => calendar.today());
    document.querySelectorAll('button[data-view]').forEach((button) => {
        button.addEventListener('click', () => calendar.changeView(button.dataset.view, true));
    });
}

export async function startCalendar() {
    const calendar = createCalendar();
    bindNavigation(calendar);

    const { eventsPath } = document.getElementById('calendar').dataset;
    if (!eventsPath) return;
    const { events, errorKey } = await loadEvents(eventsPath);
    if (events) {
        calendar.createEvents(events);
        return;
    }
    const errorMessage = document.getElementById('calendar-error');
    errorMessage.textContent = tr(errorKey);
    errorMessage.hidden = false;
}
