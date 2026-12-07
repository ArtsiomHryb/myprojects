package main

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"
)

const (
	NonceTTL    = 60 * time.Second
	MaxBodySize = 1 << 20
)

var (
	secret     []byte
	nonceMu    sync.Mutex
	usedNonces = map[string]time.Time{}
)

type Request struct {
	Nonce     string          `json:"nonce"`
	Timestamp int64           `json:"timestamp"`
	Payload   json.RawMessage `json:"payload"`
}

type Response struct {
	OK     bool            `json:"ok"`
	Result json.RawMessage `json:"result,omitempty"`
	Error  string          `json:"error,omitempty"`
}

type TaskPayload struct {
	Action string `json:"action"`
	Data   string `json:"data"`
}

func computeHMAC(nonce string, ts int64, payload []byte) string {
	h := hmac.New(sha256.New, secret)
	h.Write([]byte(nonce))
	h.Write([]byte(strconv.FormatInt(ts, 10)))
	h.Write(payload)
	return hex.EncodeToString(h.Sum(nil))
}

func cleanupNonces() {
	nonceMu.Lock()
	defer nonceMu.Unlock()
	now := time.Now()
	for n, t := range usedNonces {
		if now.Sub(t) > NonceTTL {
			delete(usedNonces, n)
		}
	}
}

func handleTask(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		return
	}

	sig := r.Header.Get("X-Signature")
	if sig == "" {
		writeJSON(w, http.StatusUnauthorized, Response{Error: "no signature"})
		return
	}

	body, err := io.ReadAll(io.LimitReader(r.Body, MaxBodySize))
	if err != nil {
		writeJSON(w, http.StatusBadRequest, Response{Error: "read body"})
		return
	}

	var req Request
	if err := json.Unmarshal(body, &req); err != nil {
		writeJSON(w, http.StatusBadRequest, Response{Error: "invalid json"})
		return
	}

	now := time.Now().Unix()
	if diff := now - req.Timestamp; diff > 60 || diff < -60 {
		writeJSON(w, http.StatusUnauthorized, Response{Error: "timestamp expired"})
		return
	}

	expected := computeHMAC(req.Nonce, req.Timestamp, req.Payload)
	if !hmac.Equal([]byte(expected), []byte(sig)) {
		writeJSON(w, http.StatusUnauthorized, Response{Error: "bad signature"})
		return
	}

	cleanupNonces()
	nonceMu.Lock()
	if _, used := usedNonces[req.Nonce]; used {
		nonceMu.Unlock()
		writeJSON(w, http.StatusConflict, Response{Error: "nonce replay"})
		return
	}
	usedNonces[req.Nonce] = time.Now()
	nonceMu.Unlock()

	var task TaskPayload
	if err := json.Unmarshal(req.Payload, &task); err != nil {
		writeJSON(w, http.StatusBadRequest, Response{Error: "invalid payload"})
		return
	}

	result, err := executeTask(task)
	if err != nil {
		writeJSON(w, http.StatusOK, Response{Error: err.Error()})
		return
	}

	writeJSON(w, http.StatusOK, Response{OK: true, Result: result})
}

func executeTask(task TaskPayload) (json.RawMessage, error) {
	switch task.Action {
	case "ping":
		res := map[string]interface{}{
			"pong": true,
			"time": time.Now().Format(time.RFC3339),
		}
		b, _ := json.Marshal(res)
		return b, nil
	case "word_count":
		words := len(strings.Fields(task.Data))
		res := map[string]interface{}{"words": words, "chars": len(task.Data)}
		b, _ := json.Marshal(res)
		return b, nil
	default:
		return nil, fmt.Errorf("unknown action: %s", task.Action)
	}
}

func writeJSON(w http.ResponseWriter, status int, v interface{}) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(v)
}

func main() {
	secretHex := os.Getenv("A2A_SECRET")
	if secretHex == "" {
		log.Fatal("A2A_SECRET не задан (32 байта hex)")
	}
	var err error
	secret, err = hex.DecodeString(secretHex)
	if err != nil || len(secret) < 16 {
		log.Fatal("A2A_SECRET должен быть hex, минимум 16 байт")
	}

	addr := os.Getenv("A2A_ADDR")
	if addr == "" {
		addr = "127.0.0.1:8765"
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/task", handleTask)
	mux.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, 200, map[string]string{"status": "ok"})
	})

	log.Printf("Go executor слушает на %s", addr)
	log.Fatal(http.ListenAndServe(addr, mux))
}
