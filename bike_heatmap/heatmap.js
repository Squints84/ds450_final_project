(function () {
    const React = window.React;
    const h = React.createElement;
    const weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
    const steps = [[234, 246, 241], [156, 222, 204], [65, 166, 146], [0, 87, 73]];
    const hourTicks = [
        [0, "12a"], [3, "3a"], [6, "6a"], [9, "9a"],
        [12, "12p"], [15, "3p"], [18, "6p"], [21, "9p"]
    ];
    const directions = {
        ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0]
    };
    const oneDecimal = new Intl.NumberFormat("en-US", {
        minimumFractionDigits: 1, maximumFractionDigits: 1
    });
    const hourLabel = (hour) => (hour % 12 || 12) + (hour < 12 ? " AM" : " PM");
    const position = (weekday, hour) => weekday * 24 + hour;

    function cellColor(value, max) {
        const scaled = (max === 0 ? 0 : value / max) * (steps.length - 1);
        const low = Math.min(Math.floor(scaled), steps.length - 2);
        const fraction = scaled - low;
        const rgb = steps[low].map((channel, index) =>
            Math.round(channel + (steps[low + 1][index] - channel) * fraction)
        );
        return "rgb(" + rgb.join(", ") + ")";
    }

    function describe(cell) {
        const hours = cell.count.toLocaleString("en-US") + (cell.count === 1 ? " hour" : " hours");
        return weekdays[cell.weekday] + " at " + hourLabel(cell.hr) + " · " +
            oneDecimal.format(cell.mean) + " rentals per hour · " + hours + " observed";
    }

    function BikeHeatmap({ id, cells = [], selection, setProps }) {
        const [activeIndex, setActiveIndex] = React.useState(null);
        const [hoverIndex, setHoverIndex] = React.useState(null);
        const [focusIndex, setFocusIndex] = React.useState(null);
        const grid = React.useRef(null);
        const available = new Map(cells.map((cell) => [position(cell.weekday, cell.hr), cell]));
        const maximum = Math.max(0, ...cells.map((cell) => cell.mean));
        const selectedIndex = selection ? position(selection.weekday, selection.hour) : null;
        const tabIndex = [activeIndex, selectedIndex, available.keys().next().value]
            .find((index) => available.has(index));
        const detail = available.get(hoverIndex) || available.get(focusIndex) || available.get(selectedIndex);

        function navigate(event, weekday, hour) {
            if (!(event.key in directions)) {
                return;
            }
            event.preventDefault();
            const [dayStep, hourStep] = directions[event.key];
            let nextDay = weekday + dayStep;
            let nextHour = hour + hourStep;
            while (nextDay >= 0 && nextDay < 7 && nextHour >= 0 && nextHour < 24) {
                const index = position(nextDay, nextHour);
                if (available.has(index)) {
                    grid.current.querySelector('[data-cell="' + index + '"]').focus();
                    return;
                }
                nextDay += dayStep;
                nextHour += hourStep;
            }
        }

        function renderCell(weekday, hour) {
            const index = position(weekday, hour);
            const cell = available.get(index);
            if (!cell) {
                return h("span", { key: index, className: "heat-cell is-missing", "aria-hidden": true });
            }

            return h("button", {
                key: index,
                type: "button",
                className: "heat-cell",
                style: { backgroundColor: cellColor(cell.mean, maximum) },
                "data-cell": index,
                "aria-label": describe(cell),
                "aria-pressed": selectedIndex === index,
                tabIndex: tabIndex === index ? 0 : -1,
                onMouseEnter: () => setHoverIndex(index),
                onMouseLeave: () => setHoverIndex(null),
                onFocus: () => { setActiveIndex(index); setFocusIndex(index); },
                onBlur: () => setFocusIndex(null),
                onClick: () => setProps({
                    selection: selectedIndex === index ? null : { weekday: weekday, hour: hour }
                }),
                onKeyDown: (event) => navigate(event, weekday, hour)
            });
        }

        if (!cells.length) {
            return h("div", { id, className: "heat-empty" }, "No hours match these filters.");
        }
        return h("div", { id, className: "heatmap" },
            h("div", { className: "heat-legend" },
                h("span", null, "Rentals per hour"),
                h("span", null, "0"),
                h("span", { className: "heat-ramp", "aria-hidden": true }),
                h("span", null, oneDecimal.format(maximum)),
                h("span", { className: "heat-legend-gap" },
                    h("span", { className: "heat-swatch is-missing", "aria-hidden": true }), "No hours"
                )
            ),
            h("div", { className: "heat-scroll" },
                h("div", { className: "heat-grid", ref: grid, role: "group", "aria-label": "Average rentals by weekday and hour" },
                    weekdays.map((name, weekday) => h(React.Fragment, { key: name },
                        h("span", { className: "heat-day", "aria-hidden": true }, name.slice(0, 3)),
                        Array.from({ length: 24 }, (_, hour) => renderCell(weekday, hour))
                    )),
                    hourTicks.map(([hour, label]) => h("span", {
                        key: label, className: "heat-tick", style: { gridColumn: (hour + 2) + " / span 3" },
                        "aria-hidden": true
                    }, label))
                )
            ),
            h("div", { className: "heat-detail", "aria-live": "polite" },
                detail ? describe(detail) : "Select a cell to compare weather at that weekday and hour."
            )
        );
    }

    window.bike_heatmap = { BikeHeatmap };
}());
