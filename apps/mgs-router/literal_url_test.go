package main

import (
	"bytes"
	"encoding/json"
	"net/http/httptest"
	"net/url"
	"os/exec"
	"reflect"
	"strings"
	"testing"
)

const literalOfferURL = "https://eggbev.com/rec-us-cc-bank-of-america-unlimited-cash-rewards/?utm_source=sms&utm_medium=g006-s&utm_campaign= s01c01g006&placement={{placement}}"

func TestLiteralDestinationAuthenticatedSave(t *testing.T) {
	a := fixture(t)
	cookie, csrf := login(t, a)
	const host = "card.eggbev.test"
	catalog := Destination{ID: "d-example-literal", Name: "Sms", URL: literalOfferURL}
	route := Route{Host: host, Path: "/Check", DestinationID: catalog.ID, Destination: catalog.URL}
	cfg := Config{Catalog: []Destination{catalog}, Routes: []Route{route}, GroupSchema: 2, RouteGroups: []string{}, DestinationGroups: []string{}, ActionSchema: 1}
	body, err := json.Marshal(cfg)
	if err != nil {
		t.Fatal(err)
	}
	h := map[string]string{"Cookie": cookie, "Content-Type": "application/json", "Origin": a.origin, "X-CSRF-Token": csrf}
	res := send(a, "POST", "/api/routes", a.adminHost, string(body), h)
	if res.Code != 200 {
		t.Fatalf("save status %d: %s", res.Code, res.Body)
	}
	var saved Config
	res = send(a, "GET", "/api/routes", a.adminHost, "", h)
	if err := json.Unmarshal(res.Body.Bytes(), &saved); err != nil {
		t.Fatal(err)
	}
	if res.Code != 200 || saved.Revision != 1 || len(saved.Catalog) != 1 || len(saved.Routes) != 1 || saved.Catalog[0].URL != literalOfferURL || saved.Routes[0].Destination != literalOfferURL {
		t.Fatal("literal field changed on save/readback")
	}
	r := send(a, "HEAD", "/Check?custom=A%2BB&x=1&x=2", host, "", nil)
	want := strings.ReplaceAll(strings.ReplaceAll(strings.ReplaceAll(literalOfferURL, " ", "%20"), "{", "%7B"), "}", "%7D") + "&custom=A%2BB&x=1&x=2"
	if r.Code != 302 || r.Header().Get("Location") != want {
		t.Fatalf("expected encoded Location and unchanged raw input, got %d %s", r.Code, r.Header().Get("Location"))
	}
	loc, err := url.Parse(r.Header().Get("Location"))
	if err != nil {
		t.Fatal(err)
	}
	if loc.Query().Get("placement") != "{{placement}}" || loc.Query().Get("utm_campaign") != " s01c01g006" || !reflect.DeepEqual(loc.Query()["x"], []string{"1", "2"}) {
		t.Fatal("destination semantics changed")
	}
}

func TestLiteralDestinationBrowserEdit(t *testing.T) {
	a := fixture(t)
	catalog := Destination{ID: "d-literal-existing", Name: "Sms QA", URL: "https://eggbev.com/rec-test/"}
	route := Route{Host: "card.eggbev.test", Path: "/Check", DestinationID: catalog.ID, Destination: catalog.URL}
	if err := a.apply(Config{Catalog: []Destination{catalog}, Routes: []Route{route}, GroupSchema: 2, RouteGroups: []string{}, DestinationGroups: []string{}, ActionSchema: 1}); err != nil {
		t.Fatal(err)
	}
	srv := httptest.NewServer(a)
	defer srv.Close()
	u, _ := url.Parse(srv.URL)
	a.origin, a.adminHost, a.secure = srv.URL, u.Host, false
	password := randomHex(24)
	if err := a.addTestUser("synthetic-url-test", password); err != nil {
		t.Fatal(err)
	}
	form := url.Values{"username": {"synthetic-url-test"}, "password": {password}}
	w := send(a, "POST", "/login", a.adminHost, form.Encode(), map[string]string{"Origin": a.origin, "Content-Type": "application/x-www-form-urlencoded"})
	if w.Code != 303 || len(w.Result().Cookies()) != 1 {
		t.Fatal("local fixture login failed")
	}
	input, _ := json.Marshal(map[string]string{"url": srv.URL, "session": w.Result().Cookies()[0].Value, "literal": literalOfferURL})
	cmd := exec.Command("/root/.local/share/mgs-router-toolchain/qa-venv/bin/python", "tests/literal_url_browser_smoke.py")
	cmd.Stdin = bytes.NewReader(input)
	out, err := cmd.CombinedOutput()
	if err != nil {
		t.Fatalf("Chromium failed: %v\n%s", err, out)
	}
	t.Log(string(out))
}

func TestLiteralDestinationKeepsQueryModes(t *testing.T) {
	const d = "https://eggbev.com/rec-test/?slot={{utm_source}}&utm_source={utm_source}&utm_content=%7Butm_content%7D&x=%2f#article"
	const raw = "utm_source=sms&again=1&again=2"
	if got := resolveQuery(d, raw); got != "https://eggbev.com/rec-test/?slot=%7B%7Butm_source%7D%7D&utm_content=&x=%2f&"+raw+"#article" {
		t.Fatalf("default query behavior: %s", got)
	}
	if got := resolveKeitaroQuery(d, raw); got != "https://eggbev.com/rec-test/?slot=%7B%7Butm_source%7D%7D&utm_source=sms&utm_content=%7Butm_content%7D&x=%2f#article" {
		t.Fatalf("Keitaro query behavior: %s", got)
	}
}

func TestLiteralDestinationRetainsValidationBoundary(t *testing.T) {
	const admin = "route.mgsdigitalcorp.com"
	hosts := map[string]bool{"card.eggbev.test": true}
	for _, bad := range []string{"http://eggbev.com/rec/?x={{x}}", "https://name:fake@eggbev.com/rec/?x={{x}}", "https://127.0.0.1/?x={{x}}", "https://route.mgsdigitalcorp.com/?x={{x}}", "https://card.eggbev.test/Check?x={{x}}", "https://eggbev.com/{path}?x={{x}}", "https://eggbev.com/?x=one\r\ntwo", "https://eggbev.com/?x=%zz"} {
		if err := validateDestination(bad, admin, hosts); err == nil {
			t.Fatalf("unsafe or malformed destination accepted: %q", bad)
		}
	}
	if err := validateDestination("https://eggbev.com/rec/?{custom_key}={{custom}}&preview=café&note=alpha beta", admin, hosts); err != nil {
		t.Fatal(err)
	}
}
