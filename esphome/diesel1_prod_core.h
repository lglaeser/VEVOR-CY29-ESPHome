#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

// Separate production candidate. The accepted up_once.h is not modified.
namespace diesel1_prod {
struct Pulse { bool high; uint32_t us; };
using Waveform = std::array<Pulse, 17>;
enum class Command { Unknown, Start, Stop, Up, Down };
enum class Manual { Power, Up, Down };
enum class ExpectedTarget { None, StartupOrRunning, Standby, ExactStatus };
enum class State { Idle, Queued, Initializing, Waiting, Sending, Verifying,
                   Confirmed, Expired, Refused, Unknown, ReconcileRequired, Reconciled, Fault };
enum class Init { Pending, Ready, Error };
enum class Completion { Pending, Done, Error };
struct EdgeSnapshot {
  uint32_t sequence = 0;
  int64_t last_us = 0;
  bool high = false, overflow = false, valid = false;
};
struct Policy {
  // Existing reviewed timing assumption, not collision-free arbitration.
  bool timing_and_polarity_reviewed = true;
  int64_t controller_period_us = 994000;
  int64_t target_after_end_us = 60000, latest_after_end_us = 70000;
  int64_t reservation_us = 545000, margin_us = 20000;
};
inline constexpr Waveform waveform(Command command) {
  const uint8_t code = command == Command::Up ? 0xB3 :
      command == Command::Down ? 0xB4 : 0xB2;
  Waveform out{};
  out[0] = {true, 30000};
  for (size_t bit = 0; bit < 8; ++bit) {
    const bool one = (code & (0x80U >> bit)) != 0;
    out[1 + 2 * bit] = {false, one ? 8000U : 4000U};
    out[2 + 2 * bit] = {true, one ? 4000U : 8000U};
  }
  return out;
}
inline constexpr bool running(uint16_t status) { return status >= 0x2C40 && status <= 0x2C45; }
// PM-approved provisional 12-V standby range; not a calibrated voltage decoder.
// Known startup/running/cooldown mappings do not overlap. No authoritative CY-29
// fault-word map is available locally. Unknown words remain inhibited; no native
// heater protection is cleared, overridden or implemented by this classifier.
inline constexpr bool standby(uint16_t status) {
  return status >= 0x200A && status <= 0x200F;
}
inline constexpr bool same_operating_state(uint16_t a, uint16_t b) {
  return a == b || (standby(a) && standby(b));
}
inline constexpr bool settled(uint16_t status) { return standby(status) || running(status); }
inline const char *expected_target_name(ExpectedTarget target) {
  switch (target) {
    case ExpectedTarget::None: return "None";
    case ExpectedTarget::StartupOrRunning: return "Startup or running";
    case ExpectedTarget::Standby: return "Provisional standby range";
    case ExpectedTarget::ExactStatus: return "Exact status";
  }
  return "Invalid";
}
inline constexpr bool cooldown(uint16_t status) {
  // Exact observed shutdown statuses only; no inferred C0 family or substages.
  return status == 0x24C0 || status == 0x2CC0 ||
      status == 0x29C0 || status == 0x28C0;
}
inline constexpr Command power_intent(uint16_t status) {
  return standby(status) ? Command::Start : running(status) ? Command::Stop : Command::Unknown;
}
inline constexpr bool eligible(Command command, uint16_t status) {
  switch (command) {
    case Command::Unknown: return false;
    case Command::Start: return standby(status);
    case Command::Stop: return running(status);
    case Command::Up: return status >= 0x2C40 && status < 0x2C45;
    case Command::Down: return status > 0x2C40 && status <= 0x2C45;
  }
  return false;
}
inline constexpr bool startup(uint16_t status) {
  // Only observed startup families, with known six-level low bytes.
  const uint16_t stage = status & 0xFF00;
  const unsigned level = status & 0xFF;
  return level >= 0x40 && level <= 0x45 &&
      (stage == 0x2000 || stage == 0x2800 || stage == 0x2900 || stage == 0x2D00);
}
inline constexpr int64_t verification_duration(Command command) {
  return command == Command::Start ? 120000000LL :
      command == Command::Stop ? 1200000000LL : 10000000LL;
}
// Compiled against the actual target C++ implementation, not the Python model.
static_assert(eligible(Command::Start, 0x200C) && !eligible(Command::Start, 0x2C40));
static_assert(eligible(Command::Start, 0x200B) && eligible(Command::Start, 0x200D));
static_assert(standby(0x200A) && standby(0x200F) && !standby(0x2040));
static_assert(!standby(0x2009) && !standby(0x2010));
static_assert(same_operating_state(0x200B, 0x200D));
static_assert(!same_operating_state(0x2C40, 0x2C41));
static_assert(eligible(Command::Stop, 0x2C45) && !eligible(Command::Stop, 0x200C));
static_assert(eligible(Command::Up, 0x2C40) && !eligible(Command::Up, 0x2C45));
static_assert(eligible(Command::Down, 0x2C45) && !eligible(Command::Down, 0x2C40));
static_assert(!eligible(Command::Up, 0x2840) && !eligible(Command::Stop, 0x2CC0));
static_assert(verification_duration(Command::Start) == 120000000LL);
static_assert(verification_duration(Command::Stop) == 1200000000LL);
static_assert(verification_duration(Command::Up) == 10000000LL);
static_assert(verification_duration(Command::Down) == 10000000LL);
static_assert(power_intent(0x200C) == Command::Start);
static_assert(power_intent(0x2C45) == Command::Stop);
static_assert(power_intent(0x2CC0) == Command::Unknown);
static_assert(!eligible(Command::Unknown, 0x200C));
static_assert(cooldown(0x24C0) && cooldown(0x2CC0) && cooldown(0x29C0) && cooldown(0x28C0));
static_assert(!cooldown(0x200C) && !cooldown(0x2C40) && !cooldown(0x27C0));
static_assert(waveform(Command::Up)[15].us == 8000 && waveform(Command::Up)[16].us == 4000);
static_assert(waveform(Command::Start)[15].us == 4000 && waveform(Command::Stop)[16].us == 8000);
static_assert(waveform(Command::Down)[11].us == 8000 && waveform(Command::Down)[12].us == 4000);
struct Exchange { uint16_t heater = 0; int64_t span_us = 0; };
inline bool between(int64_t n, int64_t lo, int64_t hi) { return n >= lo && n <= hi; }
inline bool decode_exchange(const int32_t *raw, size_t size, Exchange &out) {
  if (!raw || size != 52 || raw[51] != -40000 ||
      !between(raw[0], 28000, 32000) || !between(raw[18], 28000, 32000) ||
      !between(-int64_t(raw[17]), 800, 3000)) return false;
  int64_t span = 0;
  for (size_t i = 0; i < 51; ++i) {
    if (!raw[i] || ((raw[i] > 0) != (i % 2 == 0))) return false;
    span += raw[i] < 0 ? -int64_t(raw[i]) : int64_t(raw[i]);
  }
  uint16_t controller = 0, heater = 0;
  for (unsigned frame = 0; frame < 2; ++frame) {
    const unsigned bits = frame == 0 ? 8 : 16, offset = frame == 0 ? 1 : 19;
    uint16_t value = 0;
    for (unsigned bit = 0; bit < bits; ++bit) {
      const int64_t low = -int64_t(raw[offset + 2 * bit]);
      const int64_t high = raw[offset + 2 * bit + 1];
      const bool one = between(low, 6500, 9500) && between(high, 3000, 5200);
      const bool zero = between(low, 3000, 5200) && between(high, 6500, 9500);
      if ((!one && !zero) || !between(low + high, 10500, 13500)) return false;
      value = uint16_t((value << 1) | (one ? 1 : 0));
    }
    if (frame == 0) controller = value; else heater = value;
  }
  if (controller != 0xB6) return false;
  out = {heater, span};
  return true;
}
struct AdmissionEvidence {
  const char *last_gate = "Awaiting receive-only preflight";
  const char *last_rejection = "None";
  uint32_t invalid_frames = 0, edge_rejections = 0, cadence_rejections = 0, late_slots = 0;
  uint32_t edge_delta = 0, qualified = 0, cadence_samples = 0;
  int64_t callback_age_us = 0, period_us = 0, min_period_us = 0, max_period_us = 0;
  int64_t predicted_period_us = 0, span_us = 0, frame_end_us = 0, slot_deadline_us = 0;
};
struct Result {
  State state = State::Idle;
  Command command = Command::Unknown;
  uint32_t id = 0, validated = 0, submissions = 0, missed_opportunities = 0;
  uint16_t initial_status = 0, expected_status = 0;
  ExpectedTarget expected_target = ExpectedTarget::None;
  int64_t accepted_us = 0, admission_deadline_us = 0, submit_before_us = 0;
  int64_t submit_after_us = 0, completion_us = 0, verification_deadline_us = 0;
  bool driver_complete = false, idle_low_confirmed = false, reconciliation_required = false;
  bool shutdown_recognized = false, standby_confirmed = false;
  uint16_t shutdown_status = 0;
  int64_t shutdown_recognized_us = 0;
  const char *reason = "No command requested";
  AdmissionEvidence admission{};
};
struct Hardware {
  virtual ~Hardware() = default;
  virtual int64_t now_us() const = 0;
  virtual bool safe_idle_low() = 0;
  virtual bool begin_preflight() = 0;
  virtual bool prepare_cycle() = 0;
  virtual bool release_cycle() = 0;
  virtual Init initialize_one_step() = 0;
  virtual EdgeSnapshot edges() const = 0;
  virtual void accept_slot_boundary(int64_t deadline) = 0;
  virtual bool submit(Command) = 0;
  virtual Completion completion() const = 0;
  // Recovery never transmits. Keep ISR targets alive while stopping owned TX.
  virtual bool recover_idle() = 0;
};
class Controller {
 public:
  Controller(Hardware &hw, Policy policy = {}) : hw_(hw), policy_(policy) {}
  void boot(uint32_t pending_id = 0, bool journal_ok = true) {
    // Legacy journal contents are deliberately not an authorization input.
    // Arguments retained for regression tests of interrupted/failed journals.
    (void) pending_id; (void) journal_ok;
    result_.idle_low_confirmed = hw_.safe_idle_low();
    if (!result_.idle_low_confirmed) hard_fault("Boot idle check failed");
  }
  bool busy() const {
    return result_.state == State::Queued || result_.state == State::Initializing ||
        result_.state == State::Waiting || result_.state == State::Sending ||
        result_.state == State::Verifying;
  }
  bool fresh() const {
    const int64_t age = hw_.now_us() - observed_us_;
    return stable_ >= 3 && age >= 0 && age < 1500000;
  }
  bool can_request(Command command) const {
    return preflight_ready() && !busy() && eligible(command, observed_status_);
  }
  bool preflight_ready() const {
    return !fault_ && hardware_ready_ && fresh() && qualified_ >= 3 &&
        period_count_ >= 2 && slot_fits();
  }
  bool request_manual(Manual control) {
    // Each delivered button press is an explicit request, never a queued retry.
    // Local button delivery is its own explicit request, not an API replay.
    // Its diagnostic counter wraps without limiting command availability.
    const Command intent = control == Manual::Power ? power_intent(observed_status_) :
        control == Manual::Up ? Command::Up : Command::Down;
    if (++manual_id_ == 0) ++manual_id_;
    return accept(intent, manual_id_);
  }
  bool request(Command command, uint32_t id) {
    if (!id || id > 0x7FFFFFFF || id <= highwater_) {
      admission_reason_ = "Duplicate/nonmonotonic request ID"; return false;
    }
    // Even refused IDs are retired; a delayed duplicate cannot become eligible.
    highwater_ = id;
    return accept(command, id);
  }
  void new_api_session() { highwater_ = 0; }
  const char *restriction() const {
    if (fault_) return "Inhibited - hardware safety fault; automatic cleanup pending";
    if (busy()) return result_.state == State::Waiting ?
        "Executing - awaiting next safe slot" : "Executing - awaiting heater outcome";
    if (!hardware_ready_) return "Preparing - receive-only driver preflight";
    if (!fresh()) return "Preparing - awaiting fresh stable heater communications";
    if (cooldown(observed_status_)) return "Inhibited - cooldown; awaiting standby";
    if (startup(observed_status_)) return "Inhibited - startup; awaiting running state";
    if (!settled(observed_status_)) return "Inhibited - unrecognized heater state; fault mapping unconfirmed";
    if (qualified_ < 3 || period_count_ < 2) return "Preparing - qualifying receive edges and cadence";
    if (!slot_fits()) return "Inhibited - insufficient conservative transmission slot";
    return "None";
  }
  const char *historical_failure() const { return historical_failure_; }
 private:
  bool accept(Command command, uint32_t id) {
    if (!can_request(command)) {
      admission_reason_ = preflight_ready() && !busy() ?
          "Command ineligible for status" : restriction();
      return false;
    }
    result_ = Result{};
    result_.id = id; result_.command = command; result_.state = State::Waiting;
    result_.initial_status = observed_status_;
    result_.expected_target = command == Command::Start ? ExpectedTarget::StartupOrRunning :
        command == Command::Stop ? ExpectedTarget::Standby : ExpectedTarget::ExactStatus;
    // Only level commands have an exact expected word. Raw observations stay intact.
    result_.expected_status = command == Command::Up ? observed_status_ + 1 :
        command == Command::Down ? observed_status_ - 1 : 0;
    result_.accepted_us = hw_.now_us();
    result_.admission_deadline_us = result_.accepted_us + 60000000LL;
    result_.idle_low_confirmed = true;
    result_.reason = "Accepted; no automatic retry after a submission attempt";
    admission_reason_ = "Accepted";
    // Preflight already qualified the bus and driver. Authorization alone changes;
    // neither initialization nor a second three-frame wait is hidden after POWER.
    if (!hw_.prepare_cycle()) {
      hard_fault("Driver authorization failed"); return false;
    }
    result_.validated = qualified_;
    capture_admission();
    return true;
  }
 public:
  void invalid_exchange() {
    ++diagnostics_.invalid_frames;
    gate("Invalid pulse exchange", true);
    stable_ = 0; clear_opportunity();
  }
  void exchange(const Exchange &frame, int64_t arrival,
                const EdgeSnapshot &before, const EdgeSnapshot &after) {
    if (arrival > observed_us_ && arrival - observed_us_ >= 900000 &&
        arrival - observed_us_ <= 1100000 && same_operating_state(frame.heater, observed_status_)) {
      if (stable_ < 3) ++stable_;
    } else stable_ = 1;
    observed_status_ = frame.heater; observed_us_ = arrival;
    const int64_t estimated_start = arrival - 40000 - frame.span_us;
    if (result_.state == State::Verifying) {
      // One validated post-completion exchange can capture a brief observed
      // shutdown stage. This is recognition evidence, NOT standby completion.
      if (arrival <= result_.verification_deadline_us &&
          estimated_start > result_.completion_us && result_.command == Command::Stop &&
          cooldown(frame.heater) && !result_.shutdown_recognized) {
        result_.shutdown_recognized = true;
        result_.shutdown_status = frame.heater;
        result_.shutdown_recognized_us = arrival;
        result_.reason = "Shutdown recognized; awaiting confirmed standby";
      }
      const bool target = result_.expected_target == ExpectedTarget::StartupOrRunning ?
          (startup(frame.heater) || running(frame.heater)) :
          result_.expected_target == ExpectedTarget::Standby ? standby(frame.heater) :
          result_.expected_target == ExpectedTarget::ExactStatus &&
              frame.heater == result_.expected_status;
      if (arrival > result_.verification_deadline_us) {
        unknown("Observation deadline expired; no retransmission");
      } else if (estimated_start > result_.completion_us && target &&
                 (result_.command == Command::Start || stable_ >= 3)) {
        result_.standby_confirmed = result_.command == Command::Stop;
        result_.state = State::Confirmed;
        result_.reason = result_.command == Command::Stop ?
            "Standby confirmed; cooldown complete; causation not guaranteed" :
            "Expected heater status observed; causation not guaranteed";
      } else if (estimated_start > result_.completion_us && stable_ >= 3 &&
                 settled(frame.heater)) {
        // The old expected outcome is not an interlock on a valid current state.
        unknown("Outcome unconfirmed; current settled state established; no retransmission");
      }
    }
    if (result_.state == State::Sending) return;
    if (result_.state == State::Waiting &&
        (!same_operating_state(frame.heater, result_.initial_status) ||
         !eligible(result_.command, frame.heater))) {
      finish_unsubmitted(State::Refused, "Heater state changed before submission"); return;
    }
    const bool coherent = before.valid && after.valid && !before.high && !after.high &&
        !before.overflow && !after.overflow && before.sequence == after.sequence &&
        before.last_us == after.last_us && before.last_us > 0 &&
        between(arrival - before.last_us, 35000, 70000);
    diagnostics_.callback_age_us = arrival - before.last_us;
    diagnostics_.span_us = frame.span_us;
    if (!hardware_ready_ || !coherent) {
      ++diagnostics_.edge_rejections;
      gate("RX snapshot or callback-age check", true);
      clear_opportunity(); return;
    }
    const int64_t start = before.last_us - frame.span_us;
    // Aggregate GPIO interrupts can include activity outside the decoded frames.
    // Diagnostic only: coherent boundaries and immediate idle checks gate TX.
    diagnostics_.edge_delta = uint32_t(before.sequence - last_sequence_);
    diagnostics_.period_us = start - frame_start_;
    if (have_frame_) {
      if (!between(diagnostics_.period_us, 900000, 1100000)) {
        ++diagnostics_.cadence_rejections;
        gate("Receive cadence outside 900-1100 ms", true); clear_opportunity();
      } else {
        periods_[period_next_] = diagnostics_.period_us;
        period_next_ = (period_next_ + 1) % periods_.size();
        if (period_count_ < periods_.size()) ++period_count_;
      }
    }
    have_frame_ = true;
    frame_start_ = start; frame_end_ = before.last_us; last_sequence_ = before.sequence;
    spans_[span_next_] = frame.span_us;
    span_next_ = (span_next_ + 1) % spans_.size();
    if (span_count_ < spans_.size()) ++span_count_;
    if (qualified_ < 3) ++qualified_;
    update_prediction();
    slot_pending_ = true;
    diagnostics_.frame_end_us = frame_end_;
    diagnostics_.slot_deadline_us = frame_start_ + diagnostics_.predicted_period_us;
    hw_.accept_slot_boundary(diagnostics_.slot_deadline_us);
    gate(preflight_ready() ? "Qualified; awaiting safe slot" : "Qualifying or insufficient slot", false);
    if (result_.state == State::Waiting) {
      result_.validated = qualified_; capture_admission();
    }
  }
  void receiver_fault() { hard_fault("Receiver/ownership safety fault"); }
  void loop() {
    const int64_t now = hw_.now_us();
    if (fault_) {
      if (now >= retry_cleanup_us_) {
        retry_cleanup_us_ = now + 1000000;
        result_.idle_low_confirmed = hw_.recover_idle();
        if (result_.idle_low_confirmed) {
          fault_ = false;
          invalid_exchange();  // Require new state evidence after hardware recovery.
        }
      }
      return;
    }
    // Continuous receive-only preflight, including while awaiting heater outcome.
    // No session, transaction, request or TX authorization is needed.
    if (!hardware_ready_ && result_.state != State::Sending) {
      if (!preflight_started_) {
        if (!hw_.begin_preflight()) { hard_fault("Receive-only preflight preparation failed"); return; }
        preflight_started_ = true;
        gate("Initializing receive-only preflight", false);
      } else {
        const auto initialized = hw_.initialize_one_step();
        if (initialized == Init::Error) { hard_fault("Receive-only preflight initialization failed"); return; }
        if (initialized == Init::Ready) hardware_ready_ = true;
      }
    }
    if (have_frame_ && now - frame_end_ >= 1500000) {
      gate("Receive qualification stale", true); clear_opportunity();
    }
    if (result_.state == State::Waiting) {
      if (!fresh()) {
        finish_unsubmitted(State::Expired, "Communications lost before submission; request cancelled"); return;
      }
      if (now < result_.accepted_us || now >= result_.admission_deadline_us) {
        finish_unsubmitted(State::Expired, "Original 60-second admission deadline expired"); return;
      }
    }
    if (result_.state == State::Waiting) {
      if (!fresh()) { clear_opportunity(); return; }
      if (!eligible(result_.command, observed_status_) ||
          !same_operating_state(observed_status_, result_.initial_status)) {
        finish_unsubmitted(State::Refused, "Heater state changed before submission"); return;
      }
      if (!preflight_ready() || !slot_pending_) return;
      const auto edge = hw_.edges();
      if (!edge.valid || edge.overflow) { hard_fault("Invalid edge monitor"); return; }
      if (edge.high || edge.sequence != last_sequence_ || edge.last_us != frame_end_) {
        // A new normal frame may have started since the last qualified slot.
        // Wait for its callback; do not discard historical cadence qualification.
        slot_pending_ = false; gate("Bus changed; awaiting next qualified slot", true); return;
      }
      const int64_t elapsed = now - frame_end_;
      if (elapsed < policy_.target_after_end_us) return;
      if (elapsed > policy_.latest_after_end_us ||
          now + policy_.reservation_us + policy_.margin_us >
              diagnostics_.slot_deadline_us) {
        ++result_.missed_opportunities; ++diagnostics_.late_slots;
        slot_pending_ = false; gate("Late or insufficient slot budget", true); capture_admission(); return;
      }
      // Consume the attempt BEFORE any pad handoff/driver call. Never retry.
      result_.state = State::Sending;
      result_.submissions = 1;
      stable_ = 0;
      result_.idle_low_confirmed = false;
      result_.submit_before_us = hw_.now_us();
      gate("Submitting once", false); capture_admission();
      const bool accepted = hw_.submit(result_.command);
      result_.submit_after_us = hw_.now_us();
      if (!accepted) unknown("Submission failed/uncertain; no retransmission");
    } else if (result_.state == State::Sending) {
      const auto completed = hw_.completion();
      if (completed == Completion::Error) {
        unknown("Driver completion error; no retransmission");
      } else if (completed == Completion::Done) {
        result_.driver_complete = true;
        result_.completion_us = now;
        result_.idle_low_confirmed = hw_.release_cycle();
        reset_preflight();
        if (!result_.idle_low_confirmed) { hard_fault("Completion cleanup fault"); return; }
        result_.verification_deadline_us = now + verification_duration(result_.command);
        result_.state = State::Verifying;
        result_.reason = "Driver complete; awaiting passive heater outcome";
        stable_ = 0;
      } else if (now < result_.submit_before_us || now - result_.submit_before_us > 200000) {
        unknown("Driver completion timeout; no retransmission");
      }
    } else if (result_.state == State::Verifying) {
      if (now < result_.completion_us || now > result_.verification_deadline_us) {
        unknown("Observation deadline expired; no retransmission");
      } else if (now - observed_us_ >= 1500000) {
        unknown("Heater communications lost during verification; no retransmission");
      }
    }
  }
  const Result &result() const { return result_; }
  uint16_t observed_status() const { return observed_status_; }
  int64_t observed_us() const { return observed_us_; }
  uint32_t highwater() const { return highwater_; }
  unsigned stable_exchanges() const { return stable_; }
  bool fault() const { return fault_; }
  const char *admission_reason() const { return admission_reason_; }
  const AdmissionEvidence &diagnostics() const { return diagnostics_; }

 private:
  bool slot_fits() const {
    int64_t span = 0;
    for (unsigned i = 0; i < span_count_; ++i) if (spans_[i] > span) span = spans_[i];
    return policy_.timing_and_polarity_reviewed && span > 0 &&
        diagnostics_.predicted_period_us >= span + policy_.target_after_end_us +
            policy_.reservation_us + policy_.margin_us;
  }
  void update_prediction() {
    diagnostics_.qualified = qualified_;
    diagnostics_.cadence_samples = period_count_;
    if (!period_count_) { diagnostics_.predicted_period_us = 0; return; }
    int64_t lo = periods_[0], hi = periods_[0];
    for (unsigned i = 1; i < period_count_; ++i) {
      if (periods_[i] < lo) lo = periods_[i];
      if (periods_[i] > hi) hi = periods_[i];
    }
    diagnostics_.min_period_us = lo; diagnostics_.max_period_us = hi;
    // Eight-interval rolling history: minimum minus observed peak-to-peak variation.
    // Never extend the previous experimental bound; the existing 20-ms margin
    // remains additional. This is conservative prediction, not collision freedom.
    const int64_t predicted = lo - (hi - lo);
    diagnostics_.predicted_period_us =
        predicted < policy_.controller_period_us ? predicted : policy_.controller_period_us;
  }
  void gate(const char *reason, bool rejected) {
    diagnostics_.last_gate = reason;
    if (rejected) diagnostics_.last_rejection = reason;
  }
  void capture_admission() { result_.admission = diagnostics_; }
  void clear_opportunity() {
    have_frame_ = slot_pending_ = false; qualified_ = 0;
    period_count_ = period_next_ = span_count_ = span_next_ = 0;
    diagnostics_.qualified = diagnostics_.cadence_samples = 0;
    diagnostics_.predicted_period_us = 0;
  }
  void reset_preflight() {
    hardware_ready_ = preflight_started_ = false;
    clear_opportunity();
  }
  void finish_unsubmitted(State state, const char *reason) {
    gate(reason, false);
    capture_admission();
    result_.idle_low_confirmed = hw_.release_cycle();
    reset_preflight();
    if (!result_.idle_low_confirmed) {
      hard_fault("Unsubmitted cleanup failed"); return;
    }
    result_.state = state; result_.reason = reason;
    historical_failure_ = reason;
  }
  void unknown(const char *reason) {
    gate(reason, true);
    capture_admission();
    result_.idle_low_confirmed = hw_.release_cycle();
    reset_preflight();
    result_.reconciliation_required = false;
    result_.state = State::Unknown; result_.reason = reason;
    historical_failure_ = reason;
    if (!result_.idle_low_confirmed) {
      fault_ = true; retry_cleanup_us_ = hw_.now_us() + 1000000;
    }
  }
  void hard_fault(const char *reason) {
    gate(reason, true); capture_admission();
    fault_ = true;
    result_.idle_low_confirmed = hw_.release_cycle();
    reset_preflight();
    result_.state = State::Fault; result_.reason = reason;
    result_.reconciliation_required = false;
    historical_failure_ = reason;
    retry_cleanup_us_ = hw_.now_us() + 1000000;
    stable_ = 0;
  }
  Hardware &hw_;
  const Policy policy_;
  Result result_{};
  AdmissionEvidence diagnostics_{};
  std::array<int64_t, 8> periods_{}, spans_{};
  unsigned period_count_ = 0, period_next_ = 0, span_count_ = 0, span_next_ = 0;
  unsigned qualified_ = 0;
  bool hardware_ready_ = false, preflight_started_ = false, slot_pending_ = false;
  uint32_t highwater_ = 0, manual_id_ = 0, last_sequence_ = 0;
  uint16_t observed_status_ = 0;
  int64_t observed_us_ = 0, frame_start_ = 0, frame_end_ = 0, retry_cleanup_us_ = 0;
  unsigned stable_ = 0;
  bool fault_ = false, have_frame_ = false;
  const char *admission_reason_ = "No request";
  const char *historical_failure_ = "None";
};
inline const char *state_name(State s) {
  switch (s) {
    case State::Idle: return "Idle";
    case State::Queued: return "Queued";
    case State::Initializing: return "Initializing";
    case State::Waiting: return "Waiting";
    case State::Sending: return "Sending";
    case State::Verifying: return "Verifying";
    case State::Confirmed: return "Confirmed";
    case State::Expired: return "Expired";
    case State::Refused: return "Refused";
    case State::Unknown: return "Unknown";
    case State::ReconcileRequired: return "Reconcile required";
    case State::Reconciled: return "Reconciled";
    case State::Fault: return "Fault";
  }
  return "Invalid";
}
inline const char *command_name(Command c) {
  switch (c) {
    case Command::Unknown: return "Unknown";
    case Command::Start: return "START";
    case Command::Stop: return "STOP";
    case Command::Up: return "UP";
    case Command::Down: return "DOWN";
  }
  return "Invalid";
}
}  // namespace diesel1_prod
