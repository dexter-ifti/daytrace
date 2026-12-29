# Reading your day

Open DayTrace after starting the user service. The header selects an inclusive local date range. Click it to open presets and custom dates or use Ctrl+Left and Ctrl+Right. Use Ctrl+1 through Ctrl+7 for navigation, Tab and Enter for controls and Ctrl+R to request fresh data. The dashboard is a snapshot. Ongoing records update on the next observation, usually within ten seconds. Closing the window leaves the service running.

1. **Overview** shows observed active time, idle time, the union of process lifetimes, their overlap with human activity, leading apps and categories, and recent sessions. Check the collector status. An offline collector cannot measure the desktop.
2. **Timeline** shows a foreground lane with category colors and light idle segments. Kept awake means no input while an application, such as a call or video, held the screen on. Suspended is confirmed sleep. No data means the computer was off, no window had focus or the collector was not connected. Agent lanes separate collisions and may contain different agents at different times. Select a segment or choose its event in the keyboard-accessible list. Filters apply to both chart and list. Edit an app interval's project or category here. A correction applies to the entire stored interval, including any portion across midnight. The chart shows up to seven agent lanes. Additional sessions remain in the list.
3. **Applications** ranks active time and counts continuous runs. Open a row to assign future categories and projects or exclude that ID. Use New rule to exclude an ID before first collection. Past records are retained until deleted. Choose the recategorize option when saving a rule to apply its category to them as well. Manual corrections are kept. Browsers and terminals start uncategorized.
4. **AI Agents** lists current and completed processes for the selected range. Set up hooks once to record Claude Code and Codex however they are started. Details show ID, project source, origin, exit or signal, available markers and paired waits. Times are clipped to the selected range. An interrupted record ends at the last confirmed checkpoint. See the [adapter guide](agents.md).
5. **Projects** creates and edits projects with optional absolute local directories. Use explicit project names or opt in to matching with the wrapper. Select a date to inspect project activity and sessions. Application rules and timeline corrections are independent attribution sources.
6. **Insights** compares the previous period and shows usage trends, switching counts and frequency, and longest uninterrupted foreground runs. Switching is a neutral observation. See [definitions](architecture.md).
7. **Settings** controls desktop and agent sources, login startup, title permission, timeout, categories, retention and history. Changing the idle threshold affects future observations. Review the [data removal guide](privacy.md) before shortening retention. The login preference controls the service, independently of tracking consent.

![Dark timeline with synthetic sessions](screenshots/timeline-dark.png)

## Range controls in 0.2

The date button selects today, yesterday, this week or month to date, the previous full week or month, or an inclusive ISO range up to 366 dates. Weeks start Monday. Arrows move by the selected number of dates. Comparisons use the immediately preceding equal count of dates, even for a partial month. Missing time, including an unobserved part of today, limits comparability. The header controls all usage views and pre-fills history actions.

For more than 8,000 desktop rows the service streams totals and omits individual desktop details. Choose a shorter range to see those events. Agent detail remains subject to the session and marker limits.

## Investigating a range

Open an application from Overview to filter Timeline. Combine project, application, category and state menus, zoom by powers of two and use Earlier or Later within the range. Reset returns to the complete selection. The chart clips visible bars, while details and list durations refer to the whole selected date range. The list remains keyboard accessible for subpixel events and extra agent lanes. Unknown areas are computed before filtering. Empty space after filtering can also indicate hidden events. Open details for dates and UTC offsets.

## Optional thresholds

No goals or notifications are enabled on installation. Examples follow.

```
daytrace goals add --kind category --target Development --minutes 90
daytrace goals add --kind project --target DayTrace --minutes 240
daytrace goals add --kind limit --target Entertainment --minutes 45 --notify
daytrace goals add --kind continuous --minutes 30
daytrace goals list
daytrace goals remove --id 1
```

Schema 5 adds personal thresholds. Overview shows progress on the final selected date or Monday through that date for projects. Thresholds use only measured activity. A limit is a reminder, never an application block. Recreate a goal without --notify to disable reminders. On a refresh ending today GTK requests alerts. The service permits one per goal and period and GTK combines them into one generic desktop notification. Closing GTK stops delivery. Notification display depends on desktop policy. No background reminders or activity scores.
