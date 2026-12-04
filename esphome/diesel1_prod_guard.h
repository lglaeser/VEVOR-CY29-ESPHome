#pragma once

#include "diesel1_prod_runtime.h"

namespace diesel1_prod {
// Same electrical/ownership checks as accepted guard, with explicit reusable
// resource lifetime and per-transaction authorization instead of PoC permits.
class Guard {
 public:
  enum class Fault {
    None, BootNotIdle, RxConfiguration, ForeignInterrupt, OutputNotIdle,
    UnexpectedTxActivity, ReceiverWarning, RepeatedBoot, StartupInitialization
  };
  void early_initialize() {
    if (early_attempted_ || started_) { latch(Fault::StartupInitialization); return; }
    early_attempted_ = true;
    const esp_err_t disabled = gpio_intr_disable(GPIO_NUM_16);
    const esp_err_t typed = gpio_set_intr_type(GPIO_NUM_16, GPIO_INTR_DISABLE);
    early_ok_ = disabled == ESP_OK && typed == ESP_OK;
    if (!early_ok_) latch(Fault::StartupInitialization);
  }
  void begin(Runtime &runtime) {
    if (started_) { latch(Fault::RepeatedBoot); return; }
    started_ = true;
    if (!early_attempted_ || !early_ok_) latch(Fault::StartupInitialization);
    runtime.set_legacy_probe(this, &Guard::probe);
    runtime.set_foreign_probe(&Guard::foreign_probe);
    runtime.boot();
    if (!runtime.result().idle_low_confirmed) latch(Fault::BootNotIdle);
    if (read_rx(runtime, initial_rx_)) have_rx_ = true;
    inspect(runtime);
  }
  void loop(Runtime &runtime) {
    inspect(runtime); runtime.loop(); inspect(runtime);
  }
  void warning(Runtime &runtime, const char *tag) {
    runtime.warning(tag);
  }
  bool ready() const { return started_ && have_rx_ && fault_ == Fault::None; }
  Fault fault() const { return fault_; }
  Fault last_fault() const { return last_fault_; }
 private:
  static bool probe(const void *context) {
    return context && static_cast<const Guard *>(context)->ready();
  }
  static bool foreign_probe(const void *context) {
    return context && static_cast<const Guard *>(context)->foreign_interrupt_;
  }
  void latch(Fault fault) {
    if (fault_ == Fault::None) fault_ = fault;
    last_fault_ = fault;
  }
  void foreign() { foreign_interrupt_ = true; latch(Fault::ForeignInterrupt); }
  static bool authorized(const Runtime &runtime) {
    const auto state = runtime.result().state;
    return runtime.hardware().cycle_authorized() && runtime.result().id != 0 &&
        (state == State::Initializing || state == State::Waiting || state == State::Sending);
  }
  bool read_rx(const Runtime &runtime, gpio_io_config_t &rx) {
    if (gpio_get_io_config(GPIO_NUM_16, &rx) != ESP_OK ||
        !rx.ie || rx.oe || rx.pu || rx.pd) {
      latch(Fault::RxConfiguration); return false;
    }
    const auto &hw = runtime.hardware();
    if (!hw.owns_handler()) {
      if (GPIO.pin[16].int_type != GPIO_INTR_DISABLE || GPIO.pin[16].int_ena != 0) {
        foreign(); return false;
      }
    } else {
      const unsigned mask = hw.input_monitor_active() ? hw.owned_interrupt_mask() : 0;
      // Ownership is checked independently of authorization so owned resources
      // remain eligible for cleanup after an aborted command.
      if (!hw.owns_service() || hw.initialization_step() < 3 ||
          GPIO.pin[16].int_type != static_cast<unsigned>(hw.owned_interrupt_type()) ||
          GPIO.pin[16].int_ena != mask ||
          (hw.input_monitor_active() && (mask == 0 || hw.initialization_step() != 7))) {
        foreign(); return false;
      }
    }
    return true;
  }
  void inspect(const Runtime &runtime) {
    if (!started_) return;
    // Current checks, not historical latches, decide eligibility.
    fault_ = Fault::None;
    foreign_interrupt_ = false;
    gpio_io_config_t rx{};
    if (!read_rx(runtime, rx)) return;
    if (!have_rx_) { initial_rx_ = rx; have_rx_ = true; }
    if (!Adapter::same_rx_config(initial_rx_, rx)) {
      latch(Fault::RxConfiguration); return;
    }
    const auto &hw = runtime.hardware();
    const auto &r = runtime.result();
    const bool allowed = authorized(runtime);
    const unsigned phase = hw.initialization_step();
    // RX-only preflight may own the input ISR/driver resources without a command.
    // TX remains disabled/detached (except its detached initialization self-check).
    const bool preflight = hw.preflight_authorized();
    if (phase > 7 || r.submissions > 1 ||
        (hw.owns_tx_channel() && !hw.owns_service()) ||
        (hw.tx_enabled() && (!allowed || r.state != State::Sending || !hw.owns_tx_channel())) ||
        (hw.owns_handler() && (!preflight || !hw.owns_service() || phase < 3)) ||
        (hw.input_monitor_active() && !hw.owns_handler())) {
      latch(Fault::UnexpectedTxActivity); return;
    }
    if (r.state == State::Waiting || r.state == State::Sending) {
      if (!allowed || phase != 7 || !hw.owns_service() || !hw.owns_handler() ||
          !hw.owns_tx_channel() || !hw.input_monitor_active() ||
          (r.state == State::Waiting && hw.tx_enabled())) {
        latch(Fault::UnexpectedTxActivity); return;
      }
    }
    if (r.state == State::Sending) {
      if (r.submissions != 1 || !hw.tx_enabled() ||
          !hw.pad_attached() || !hw.owned_output_route_confirmed())
        latch(Fault::UnexpectedTxActivity);
      return;
    }
    if (hw.pad_attached()) { latch(Fault::UnexpectedTxActivity); return; }
    if ((!preflight && (hw.owns_handler() || hw.input_monitor_active())) ||
        hw.tx_enabled() || !r.idle_low_confirmed) {
      latch(Fault::OutputNotIdle); return;
    }
    if (!Adapter::gpio17_latch_low()) latch(Fault::OutputNotIdle);
  }
  gpio_io_config_t initial_rx_{};
  bool started_ = false, have_rx_ = false, early_attempted_ = false, early_ok_ = false;
  bool foreign_interrupt_ = false;
  Fault fault_ = Fault::None, last_fault_ = Fault::None;
};
inline Guard &guard() { static Guard instance; return instance; }
}  // namespace diesel1_prod
