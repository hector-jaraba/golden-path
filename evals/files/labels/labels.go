package labels

func stateLabel(code string) string {
	switch code {
	case "R":
		return "Ready"
	case "H":
		return "Held"
	default:
		return "Unknown"
	}
}

func Card(code string) string { return stateLabel(code) }
func List(code string) string { return stateLabel(code) }

type Entry struct{ Key, Label string }

func Receipt(code string) string {
	for _, row := range []Entry{{"R", "Ready"}, {"H", "Held"}} {
		if row.Key == code {
			return row.Label
		}
	}
	return "Unknown"
}

// Overlay entries are supplied in priority order. Repeated keys are legal.
func Overlay(code string, entries []Entry) string {
	for _, row := range entries {
		if row.Key == code {
			return row.Label
		}
	}
	return "Unknown"
}
