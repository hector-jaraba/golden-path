package worker

import "net/http"

func Send(request *http.Request) (*http.Response, error) {
	return http.DefaultClient.Do(request)
}
