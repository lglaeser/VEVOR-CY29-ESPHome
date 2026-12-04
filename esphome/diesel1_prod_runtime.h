#pragma once

#include "diesel1_prod_adapter.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"
#include <esp_random.h>
#include <cstdio>
#include <vector>

namespace diesel1_prod {
inline constexpr const char *REVISION = "diesel1-reliability-2";
class Runtime {
 public:
  Runtime() : hardware_(policy_), control_(hardware_, policy_) {}
  void set_legacy_probe(const void *context, bool (*safe)(const void *)) {
    guard_context_ = context; guard_safe_ = safe;
  }
  void set_foreign_probe(bool (*foreign)(const void *)) { foreign_ = foreign; }
  void boot() {
    if (booted_) return;
    rotate_session();
    control_.boot();
    booted_ = true;
  }
  bool ready() const {
    return booted_ && guard_safe_ && guard_safe_(guard_context_) &&
        !receiver_warning_ && !warning_pending_ && control_.preflight_ready();
  }
  bool request(Command command, const char *session, int request_id) {
    // Existing API anti-replay contract remains; it is never needed for recovery
    // or button operation. Retire IDs even during temporary command restrictions.
    if (!session || std::strcmp(session, session_) != 0 || request_id <= 0) {
      api_reason_ = "API session/request ID invalid; buttons unaffected"; return false;
    }
    const bool accepted = ready() ?
        control_.request(command, static_cast<uint32_t>(request_id)) :
        retire_request(static_cast<uint32_t>(request_id));
    api_reason_ = accepted ? "Accepted" : control_.admission_reason();
    if (control_.highwater() == 0x7FFFFFFF) rotate_session();
    return accepted;
  }
  bool can_request(Command command) const {
    return ready() && control_.can_request(command);
  }
  bool manual(Manual control) {
    const bool accepted = ready() && control_.request_manual(control);
    if (!accepted) ESP_LOGW("diesel1", "Button refused: %s; %s",
        active_restriction(), control_.admission_reason());
    return accepted;
  }
  bool request_reconcile(const char *session, int transaction_id, int expected_status) {
    // Compatibility endpoint only. No state changes, credentials or transmission.
    (void) session; (void) transaction_id; (void) expected_status;
    return false;
  }
  void loop() {
    if (!booted_) return;
    hardware_.foreign_input_owner(foreign_ && foreign_(guard_context_));
    if (warning_pending_) {
      warning_pending_ = false;
      receiver_warning_ = true;
      control_.receiver_fault();
    }
    const bool unsafe = !guard_safe_ || !guard_safe_(guard_context_);
    if (unsafe && !guard_was_unsafe_ && !control_.fault()) control_.receiver_fault();
    guard_was_unsafe_ = unsafe;
    // Cleanup continues even with a guard fault. It only touches owned resources.
    // A restored guard cannot authorize transmission without a new explicit request.
    if (!unsafe || control_.fault()) control_.loop();
    if (receiver_warning_ && !control_.fault() && control_.fresh()) {
      receiver_warning_ = false;
      ESP_LOGI("diesel1", "Receiver recovered from warning; fresh validated exchanges");
    }
    sync_scheduling();
    log_changes();
  }
  void raw(const std::vector<int32_t> &raw) {
    if (!booted_) return;
    const auto before = hardware_.edges();
    Exchange frame{};
    if (!decode_exchange(raw.data(), raw.size(), frame)) {
      control_.invalid_exchange(); sync_scheduling(); return;
    }
    const auto after = hardware_.edges();
    control_.exchange(frame, hardware_.now_us(), before, after);
    sync_scheduling();
  }
  void warning(const char *tag) {
    // Logger callback is a RAM latch only.
    if (std::strcmp(tag, "remote_receiver") == 0 || std::strstr(tag, "rmt") != nullptr)
      warning_pending_ = true;
  }
  const char *active_restriction() const {
    if (!booted_) return "Preparing - boot initialization";
    if (!guard_safe_ || !guard_safe_(guard_context_)) return "Inhibited - active GPIO/driver safety restriction";
    if (receiver_warning_ || warning_pending_) return "Preparing - receiver recovery and fresh communications";
    return control_.restriction();
  }
  std::string control_status() const {
    const char *restriction = active_restriction();
    if (std::strcmp(restriction, "None") != 0) return restriction;
    return running(control_.observed_status()) ? "Ready - running" : "Ready - standby";
  }
  std::string diagnostic_result() const {
    const auto text = std::string("Last command: ") + result().reason +
        "; Admission: " + result().admission.last_gate +
        "; Historical failure: " + control_.historical_failure();
    return text.substr(0, 250);  // HA text-state limit; complete evidence remains in API.
  }
  const char *session() const { return session_; }
  const Controller &control() const { return control_; }
  const Result &result() const { return control_.result(); }
  const Adapter &hardware() const { return hardware_; }
  bool high_frequency_requested() const { return control_.result().state == State::Waiting; }
  template<class Root> void report(Root &root) const {
    const auto &r = control_.result();
    root["revision"] = REVISION;
    root["session"] = session_;
    root["request_id"] = r.id;
    root["request_id_highwater"] = control_.highwater();
    root["state"] = state_name(r.state);
    root["command"] = r.id ? command_name(r.command) : "None";
    root["reason"] = r.reason;
    root["last_admission_reason"] = control_.admission_reason();
    root["last_api_admission_reason"] = api_reason_;
    root["active_restriction"] = active_restriction();
    root["historical_failure"] = control_.historical_failure();
    root["busy"] = control_.busy();
    root["ready"] = ready();
    root["controller_fault"] = control_.fault();
    root["reconciliation_required"] = r.reconciliation_required;
    root["observed_status"] = control_.observed_status();
    root["status_fresh"] = control_.fresh();
    root["stable_exchanges"] = control_.stable_exchanges();
    root["initial_status"] = r.initial_status;
    root["expected_status"] = r.expected_status;
    root["expected_target"] = expected_target_name(r.expected_target);
    root["validated_exchanges"] = r.validated;
    root["preflight_ready"] = control_.preflight_ready();
    root["preflight_authorized"] = hardware_.preflight_authorized();
    const auto &d = control_.diagnostics();
    root["admission_gate"] = d.last_gate;
    root["admission_last_rejection"] = d.last_rejection;
    root["admission_invalid_frames"] = d.invalid_frames;
    root["admission_edge_rejections"] = d.edge_rejections;
    root["admission_cadence_rejections"] = d.cadence_rejections;
    root["admission_late_slots"] = d.late_slots;
    root["admission_edge_delta"] = d.edge_delta;
    root["admission_callback_age_us"] = d.callback_age_us;
    root["admission_qualified"] = d.qualified;
    root["admission_cadence_samples"] = d.cadence_samples;
    root["admission_period_us"] = d.period_us;
    root["admission_min_period_us"] = d.min_period_us;
    root["admission_max_period_us"] = d.max_period_us;
    root["admission_predicted_period_us"] = d.predicted_period_us;
    root["admission_slot_deadline_us"] = d.slot_deadline_us;
    root["transaction_admission_gate"] = r.admission.last_gate;
    root["transaction_admission_last_rejection"] = r.admission.last_rejection;
    root["transaction_admission_invalid_frames"] = r.admission.invalid_frames;
    root["transaction_admission_edge_rejections"] = r.admission.edge_rejections;
    root["transaction_admission_cadence_rejections"] = r.admission.cadence_rejections;
    root["transaction_admission_late_slots"] = r.admission.late_slots;
    root["transaction_admission_qualified"] = r.admission.qualified;
    root["transaction_admission_cadence_samples"] = r.admission.cadence_samples;
    root["transaction_admission_edge_delta"] = r.admission.edge_delta;
    root["transaction_admission_callback_age_us"] = r.admission.callback_age_us;
    root["transaction_admission_min_period_us"] = r.admission.min_period_us;
    root["transaction_admission_max_period_us"] = r.admission.max_period_us;
    root["transaction_admission_predicted_period_us"] = r.admission.predicted_period_us;
    root["transaction_admission_slot_deadline_us"] = r.admission.slot_deadline_us;
    root["transaction_admission_span_us"] = r.admission.span_us;
    root["transaction_admission_frame_end_us"] = r.admission.frame_end_us;
    root["submission_attempts"] = r.submissions;
    root["total_driver_calls"] = hardware_.total_driver_calls();
    root["missed_opportunities"] = r.missed_opportunities;
    root["accepted_us"] = r.accepted_us;
    root["admission_deadline_us"] = r.admission_deadline_us;
    root["submit_before_us"] = r.submit_before_us;
    root["submit_after_us"] = r.submit_after_us;
    root["completion_us"] = r.completion_us;
    root["verification_deadline_us"] = r.verification_deadline_us;
    root["driver_complete"] = r.driver_complete;
    root["shutdown_recognized"] = r.shutdown_recognized;
    root["shutdown_status"] = r.shutdown_status;
    root["shutdown_recognized_us"] = r.shutdown_recognized_us;
    root["standby_confirmed"] = r.standby_confirmed;
    root["idle_latch_and_route_confirmed"] = r.idle_low_confirmed;
    root["driver_error"] = hardware_.last_error();
    root["journal_error"] = hardware_.journal_error();
    root["journal_used"] = false;
    root["tx_pad_attached"] = hardware_.pad_attached();
    root["tx_handler_owned"] = hardware_.owns_handler();
    root["tx_service_owned"] = hardware_.owns_service();
    root["high_frequency_requested"] = high_frequency_requested();
    root["start_eligible"] = can_request(Command::Start);
    root["stop_eligible"] = can_request(Command::Stop);
    root["up_eligible"] = can_request(Command::Up);
    root["down_eligible"] = can_request(Command::Down);
    root["collision_free_guarantee"] = false;
    root["note"] = "Read-only; observed outcomes do not prove causation; no automatic retransmission";
  }
 private:
  // Consume a refused API ID without allowing a later duplicate to become live.
  bool retire_request(uint32_t id) { return control_.request(Command::Unknown, id); }
  void rotate_session() {
    std::snprintf(session_, sizeof(session_), "%08lx%08lx%08lx%08lx",
        static_cast<unsigned long>(esp_random()), static_cast<unsigned long>(esp_random()),
        static_cast<unsigned long>(esp_random()), static_cast<unsigned long>(esp_random()));
    control_.new_api_session();
  }
  void log_changes() {
    const char *restriction = active_restriction();
    if (restriction != logged_restriction_) {
      ESP_LOGI("diesel1", "Current restriction: %s", restriction);
      logged_restriction_ = restriction;
    }
    if (result().reason != logged_reason_) {
      ESP_LOGI("diesel1", "Command outcome: %s", result().reason);
      logged_reason_ = result().reason;
    }
    if (control_.historical_failure() != logged_failure_) {
      ESP_LOGW("diesel1", "Historical failure (not an interlock): %s", control_.historical_failure());
      logged_failure_ = control_.historical_failure();
    }
  }
  void sync_scheduling() {
    if (control_.result().state == State::Waiting) admission_loop_.start();
    else admission_loop_.stop();
  }
  const Policy policy_{};
  Adapter hardware_;
  Controller control_;
  esphome::HighFrequencyLoopRequester admission_loop_;
  const void *guard_context_ = nullptr;
  bool (*guard_safe_)(const void *) = nullptr;
  bool (*foreign_)(const void *) = nullptr;
  bool booted_ = false, receiver_warning_ = false, warning_pending_ = false;
  bool guard_was_unsafe_ = false;
  const char *api_reason_ = "No API request";
  const char *logged_restriction_ = nullptr, *logged_reason_ = nullptr, *logged_failure_ = nullptr;
  char session_[33]{};
};
inline Runtime &runtime() {
  static Runtime instance;
  return instance;
}
}  // namespace diesel1_prod
