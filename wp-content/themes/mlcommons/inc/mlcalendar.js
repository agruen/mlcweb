function tzd_to_date(tzDate) {
  const y = tzDate.getFullYear();
  const m = tzDate.getMonth() + 1;
  const d = tzDate.getDate();
  return new Date([y, m, d]);
}

const Calendar = window.tui.Calendar;
const DatePicker = tui.DatePicker;

let isResizing = false;
let event_popups = {};
let datepicker_start_date = new Date();
let calendar_query_args = {
  start: false,
  end: false
};


const views = ['day', 'week', 'month'];
const wrapper = document.getElementsByClassName('calendar-wrapper')[0];
const container = document.getElementsByClassName('mlc-cal')[0];
const toolbar = document.getElementsByClassName('mlc-cal-tools')[0];
const calendar_html_data = document.getElementById(container.id + '-data');
const calendar_data = JSON.parse(calendar_html_data.value.trim());
const calendars = calendar_data.calendars;
const calendar_ids = calendar_data.calendar_ids;
const enable_toolbar = 'yes' === wrapper.getAttribute('data-enable-toolbar') ? true : false;
const enable_calendar_switch = 'yes' === wrapper.getAttribute('data-enable-cal-switch') ? true : false;
const enable_nav = 'yes' === wrapper.getAttribute('data-enable-nav') ? true : false;
const default_view = wrapper.getAttribute('data-default-view') ? wrapper.getAttribute('data-default-view') : 'week';
const navigationButtons = {

  today: {
    text: 'Today',
    click: function () {
      calendar.today();
      datepicker.setDate(new Date());
      updateCurrentDate();
    }
  },

  prev: {
    text: '«',
    click: function () {
      calendar.prev();
      updateCurrentDate();
      datepicker.setDate(tzd_to_date(calendar.getDate()));
    }
  },

  next: {
    text: '»',
    click: function () {
      calendar.next();
      updateCurrentDate();
      datepicker.setDate(tzd_to_date(calendar.getDate()));
    }
  },
  datepicker: {
    text: 'Datepicker',
    click: function () {
      datepicker.open();

    }
  },
};

const options = {

  isReadOnly: true,
  useCreationPopup: false,
  useDetailPopup: false,
  gridSelection: false,
  usageStatistics: false,
  navigation: true,
  defaultView: default_view,
  calendars: calendars,
  theme: {
    week: {
      timeGridLeft: {
        width: '40px',
      },
    },
    common: {
      backgroundColor: 'white',
      today: {
        color: '#ff4194',
      },
    },
  },
  week: {
    workweek: true,
    taskView: false,
    eventView: ['time', 'allday'],
    filter: function (schedule) {
      return schedule.category !== 'milestone';
    }
  },
  month: {
    isAlways6Weeks: false
  },
  schedule: {
    filter: function (schedule) {
      return schedule.category !== 'milestone';
    }
  },
  template: {
    monthMoreClose() {
      return 'X';
    },
    time: function (event) {

      var r = '<span class="title">' + event.title + '</span>';
      var st = et = '';
      if (!event.isAllDay) {

        st = '<span class="start">' + event.start.getHours().toString().padStart(2, '0') + ':' + event.start.getMinutes().toString().padStart(2, '0') + '</span>';
        et = '<span class="end"><span class="sep">-</span>' + event.end.getHours().toString().padStart(2, '0') + ':' + event.end.getMinutes().toString().padStart(2, '0') + '</span>';

        r = st + et + r;

      }
      return '<span class="title-time" title="' + event.title + '">' + r + '</span>';
    },
    monthDayname: function (dayname) {
      return '<span class="tui-full-calendar-dayname-name">' + dayname.label + '</span>';
    },
  },
};

const views_div = document.createElement('div');
const calendars_div = document.createElement('div');
const nav_div = document.createElement('div');
const datepicker_div = document.createElement('div');

nav_div.setAttribute('id', 'calendar-nav');
views_div.setAttribute('id', 'calendar-views');
calendars_div.setAttribute('id', 'calendar-list');
//currdate_div.setAttribute('id', 'current-date');
datepicker_div.setAttribute('id', 'datepicker-container');

for (let key in navigationButtons) {
  const btn = document.createElement('button');
  btn.textContent = navigationButtons[key].text;
  btn.onclick = navigationButtons[key].click;
  btn.classList.add('nav-' + key);
  btn.classList.add('cal-button');
  nav_div.appendChild(btn);
}


views.forEach(view => {
  const btn = document.createElement('button');
  btn.textContent = view.substring(0, 1).toUpperCase();
  btn.setAttribute('title', view.toUpperCase());
  btn.onclick = () => changeView(view, true);
  btn.classList.add('view-' + view);
  btn.classList.add('cal-button');
  views_div.appendChild(btn);
});

let viewAllBtn = document.createElement('button');
viewAllBtn.textContent = 'All';
viewAllBtn.onclick = () => showAllCalendars();
viewAllBtn.classList.add('cal-button');
viewAllBtn.classList.add('calendar-all');
viewAllBtn.setAttribute('id', 'calendar-all');
calendars_div.prepend(viewAllBtn);


var datepicker_placeholder = document.getElementById('tui-datepicker-placeholder');
var datepicker_wrapper = datepicker_placeholder.parentNode;
datepicker_wrapper.removeChild(datepicker_placeholder);

datepicker_div.appendChild(datepicker_placeholder);
toolbar.appendChild(calendars_div);
toolbar.appendChild(datepicker_div);
toolbar.appendChild(nav_div);
//toolbar.appendChild(currdate_div);
toolbar.appendChild(views_div);


wrapper.prepend(toolbar);




var close_popup = document.querySelector('#calendar-popup-event .close a');
close_popup.addEventListener('click', function (e) {
  e.preventDefault();
  var popup = document.getElementById('calendar-popup-event');
  popup.classList.remove('visible');
});

document.addEventListener('click', function (event) {
  if (event.target.classList.contains('toastui-calendar-more')) {
    const seeMorePopup = event.target.closest('.toastui-calendar-see-more');
    const closeButton = document.createElement('button');
    closeButton.textContent = 'Close';
    closeButton.addEventListener('click', () => {
      seeMorePopup.style.display = 'none';
    });
    seeMorePopup.appendChild(closeButton);
  }
});

const calendar = new Calendar(container, options);

calendar.on('clickEvent', function (eventData) {
  showCustomPopup(eventData);
});

wrapper.setAttribute('data-view', default_view);
wrapper.setAttribute('data-calendar', 'all');
loadCalendarEvents(calendar_query_args);


function showAllCalendars() {
  wrapper.setAttribute('data-calendar', 'all');
  calendar.setCalendarVisibility(calendar_ids, true);
  calendar.render(true);
  for (let i = 0; i < calendars.length; i++) {
    var b = document.querySelector('#calendar-list .calendar-' + calendars[i]['id']);
    b.classList.remove('active');
  }

  var ba = document.querySelector('#calendar-list .calendar-all');
  ba.classList.add('active');
  setTimeout(function () {
    updateWidget();
  }, 50);
}

function getMonthName(month) {
  var monthNames = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  return monthNames[month];
}
function updateCalendarSwitch(calendar_ids) {
  calendars.forEach(cal => {
    let btn = document.getElementById('calendar-' + cal.id);
    btn.classList.add('empty');
  });

  for (var i = 0; i < calendar_ids.length; i++) {
    let btn = document.getElementById('calendar-calendar-' + calendar_ids[i]);
    btn.classList.remove('empty');
  }
}
function updateToolButtons(args) {
  var view = wrapper.getAttribute('data-view');
  var calendarId = wrapper.getAttribute('data-calendar');
  while (calendars_div.firstChild) {
    calendars_div.removeChild(calendars_div.firstChild);
  }


  calendars.forEach(cal => {
    const btn = document.createElement('button');
    btn.textContent = cal.name;
    btn.setAttribute('id', 'calendar-' + cal.id);
    btn.style.backgroundColor = cal.bgColor;
    btn.onclick = () => changeCalendar(cal.id);
    btn.classList.add('calendar-' + cal.id);
    btn.classList.add('cal-button');
    calendars_div.appendChild(btn);
  });
  let viewAllBtn = document.createElement('button');
  viewAllBtn.textContent = 'All';
  viewAllBtn.onclick = showAllCalendars;
  viewAllBtn.classList.add('cal-button');
  viewAllBtn.classList.add('calendar-all');
  calendars_div.prepend(viewAllBtn);

  if (calendarId) {
    for (let i = 0; i < calendars.length; i++) {
      var b = document.querySelector('#calendar-list .calendar-' + calendars[i]['id']);
      b.classList.remove('active');
    }
    var ba = document.querySelector('#calendar-list .calendar-' + calendarId);
    ba.classList.add('active');
  }
  if (view) {
    for (let key in views) {
      var b = document.querySelector('#calendar-views .view-' + views[key]);
      b.classList.remove('active');
    }

    var ba = document.querySelector('#calendar-views .view-' + view);
    ba.classList.add('active');

  }
}

function updateCurrentDate() {
  var currentView = calendar.getViewName();
  var currentDate = '';
  switch (currentView) {
    case 'day':
      var dayNames = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
      var cdate = new Date(calendar.getDate());
      currentDate = dayNames[cdate.getDay()] + ' ' + getMonthName(cdate.getMonth()) + ', ' + cdate.getDate() + '-' + cdate.getFullYear();
      break;
    case 'week':
      var startDate = new Date(calendar.getDateRangeStart());
      var endDate = new Date(calendar.getDateRangeEnd());
      if (getMonthName(endDate.getMonth()) !== getMonthName(startDate.getMonth())) {
        currentDate = getMonthName(startDate.getMonth()) + ', ' + startDate.getDate() + ' to ' + getMonthName(endDate.getMonth()) + ', ' + endDate.getDate() + ' / ' + startDate.getFullYear();
      } else {
        currentDate = getMonthName(endDate.getMonth()) + ', ' + startDate.getDate() + ' to ' + endDate.getDate() + ' ' + ' / ' + startDate.getFullYear();
      }


      break;
    case 'month':
      var startDate = new Date(calendar.getDateRangeStart());
      var endDate = new Date(calendar.getDateRangeEnd());
      currentDate = getMonthName(startDate.getMonth()) + ', ' + startDate.getDate() + ' - ' + startDate.getFullYear() + ' to ' +
        getMonthName(endDate.getMonth()) + ', ' + endDate.getDate() + ' - ' + endDate.getFullYear();
      break;
  }
  //document.getElementById('current-date').innerText = currentDate;
  document.querySelector('#calendar-nav .nav-datepicker').textContent = currentDate;




}

function changeCalendar(calendarId) {
  wrapper.setAttribute('data-calendar', calendarId);
  calendar.setCalendarVisibility(calendar_ids, false);
  calendar.setCalendarVisibility(calendarId, true);
  calendar.render(true);
  updateToolButtons();
  setTimeout(function () {
    updateWidget();
  }, 50);
}

function changeView(view, reload) {
  wrapper.setAttribute('data-view', view);
  calendar.changeView(view);
  updateCurrentDate();
  if (reload) {
    loadCalendarEvents({start: true, end: true});
  }
}


function showCustomPopup(event) {
  const eid = event.event.id;
  const popup = document.getElementById('calendar-popup-event');
  const content = document.querySelector('#calendar-popup-event .content');
  if (!event_popups.hasOwnProperty(eid)) {
    wrapper.classList.add('ajaxing');
    var data = {};
    data.action = 'gcal_get_event';
    data.eid = eid;
    var formData = new FormData();
    for (var key in data) {
      formData.append(key, data[key]);
    }

    var xhr = new XMLHttpRequest();

    xhr.onreadystatechange = function () {
      if (xhr.readyState === XMLHttpRequest.DONE) {
        wrapper.classList.remove('ajaxing');
        if (xhr.status === 200) {
          var response = JSON.parse(xhr.responseText);
          content.innerHTML = response.html;
          event_popups[eid] = response.html;
          popup.classList.add('visible');
          popup.setAttribute('eid', eid);
        } else {
          console.error('Error fetching event:', xhr.statusText);
        }
      }
    };

    xhr.open('GET', mlcalendar_options.restapiurl + '/' + eid);
    xhr.send();

  } else {
    content.innerHTML = event_popups[eid];
    popup.classList.add('visible');

  }



  return;//<p>... "' + event.event.title + '" ...</p>';

}

function setAllDayView(mode) {
  if (mode) {
    wrapper.setAttribute('data-allday', 'yes');
  } else {
    wrapper.setAttribute('data-allday', 'no');
  }

}

function updateWidget() {
  let panel = container.querySelector('.toastui-calendar-layout');
  let h = 0;
  Array.from(panel.children).forEach(child => {
    if (child.offsetParent !== null) {
      h += child.offsetHeight;
    }
  });
  wrapper.style.height = (h + toolbar.offsetHeight) + 'px';


  let today = container.querySelector('.toastui-calendar-weekday-grid-date-decorator');

  if (container.querySelectorAll('.toastui-calendar-daygrid-cell.today').length) {
    container.querySelector('.toastui-calendar-daygrid-cell.today').classList.remove('today');
  }

  if (today) {
    today.closest('.toastui-calendar-daygrid-cell').classList.add('today');
  }
}


function loadCalendarEvents(args) {

  calendar.clear();

  wrapper.classList.add('ajaxing');
  if (!args.start) {
    args.start = wrapper.getAttribute('data-start');
  }
  if (!args.end) {
    args.end = wrapper.getAttribute('data-end');
  }
  var startDate = new Date(calendar.getDateRangeStart());
  startDate.setHours(0, 0, 0, 0);
  args.start = startDate.toISOString();
  var endDate = new Date(calendar.getDateRangeEnd());
  endDate.setHours(23, 59, 59, 999);
  args.end = endDate.toISOString();

  var data = args;
  data.view = calendar.getViewName();

  var queryParams = new URLSearchParams(data).toString();
  var url = mlcalendar_options.restapiurl + '?' + queryParams;
  var xhr = new XMLHttpRequest();

  xhr.onreadystatechange = function () {
    if (xhr.readyState === XMLHttpRequest.DONE) {
      wrapper.classList.remove('ajaxing');
      if (xhr.status === 200) {
        var response = JSON.parse(xhr.responseText);
        updateCurrentDate();
        updateToolButtons();
        setAllDayView(false);
        if (response.events.length) {
          calendar.createEvents(response.events);
          if ('all' !== wrapper.getAttribute('data-calendar')) {
            changeCalendar(wrapper.getAttribute('data-calendar'));
          }


          updateCalendarSwitch(response.calendars_in_view);
          let week = {
            hourStart: response.hours[0],
            hourEnd: response.hours[1],
            eventView: response.allday_view ? ['time', 'allday'] : ['time']
          };
          calendar.setOptions({
            week: week
          });
          if (response.allday_view) {
            setAllDayView(true);

          }
        }
        calendar.render(true);
        setTimeout(function () {
          updateWidget();
        }, 50);

      } else {
        console.error('Error fetching updated events:', xhr.statusText);
      }
    }
  };
  //xhr.open('POST', mlcalendar_options.ajaxurl);
  xhr.open('GET', url);
  xhr.send();
}



const datepicker_container = document.getElementById('tui-date-picker-container');
const datepicker_target = document.getElementById('tui-date-picker-target');
const datepicker = new DatePicker(datepicker_container, {
  input: {
    element: datepicker_target
  },

  calendar: {
    showToday: true
  },
  beforeShowDay: function (date) {
    console.log(date);
    var show = true;
    if (date.getDay() == 6 || date.getDay() == 0)
      show = false
    return [show];
  },
  date: new Date(datepicker_start_date.getFullYear(), datepicker_start_date.getMonth(), datepicker_start_date.getDate())
});

datepicker.on('change', () => {
  calendar.setDate(datepicker.getDate());
  loadCalendarEvents({start: true, end: true});
});


window.addEventListener('resize', (event) => {
  updateWidget();
  if (!isResizing) {
    isResizing = true;
    requestAnimationFrame(() => {
      updateWidget();
    });
  }
});