package labels

import "testing"

func TestStateViews(t *testing.T) {
	for _, view := range []func(string) string{Card, List, Receipt} {
		for _, row := range []Entry{{"R", "Ready"}, {"H", "Held"}, {"r", "Unknown"}, {"", "Unknown"}} {
			if view(row.Key) != row.Label {
				t.Errorf("unexpected label for %q", row.Key)
			}
		}
	}
}

func TestOverlay(t *testing.T) {
	entries := []Entry{{"R", "Priority"}, {"R", "Backup"}}
	if Overlay("R", entries) != "Priority" || Overlay("H", entries) != "Unknown" {
		t.Error("unexpected overlay label")
	}
}
