#pragma once

#include "diesel1_prod_core.h"
#include <cstring>
#include <sdkconfig.h>
#if !CONFIG_IDF_TARGET_ESP32
#error "Diesel1 production candidate is restricted to classic ESP32"
#endif
#include <driver/gpio.h>
#include <driver/rmt_tx.h>
#include <driver/rmt_encoder.h>
#include <esp_memory_utils.h>
#include <esp_timer.h>
#include <soc/gpio_reg.h>
#include <soc/gpio_sig_map.h>
#include <soc/gpio_struct.h>
#include <freertos/FreeRTOS.h>
#include <freertos/portmacro.h>

namespace diesel1_prod {
// Derived from accepted GPIO17 adapter; no constructor I/O or PoC permit access.
class Adapter final : public Hardware {
 public:
  explicit Adapter(Policy policy = {}) : policy_(policy) {}
  int64_t now_us() const override { return esp_timer_get_time(); }
  bool safe_idle_low() override {
    // Detach BEFORE stopping owned TX. No driver, buffer or ISR target is freed.
    bool ok = gpio_set_level(GPIO_NUM_17, 0) == ESP_OK;
    esp_rom_gpio_connect_out_signal(GPIO_NUM_17, SIG_GPIO_OUT_IDX, false, false);
    ok = (gpio_set_direction(GPIO_NUM_17, GPIO_MODE_OUTPUT) == ESP_OK) && ok;
    pad_attached_ = false;
    if (handler_owned_ && !foreign_owner_) {
      const bool disabled = gpio_intr_disable(GPIO_NUM_16) == ESP_OK;
      const bool removed = disabled && gpio_isr_handler_remove(GPIO_NUM_16) == ESP_OK;
      if (removed) handler_owned_ = false;
      ok = removed && (gpio_set_intr_type(GPIO_NUM_16, GPIO_INTR_DISABLE) == ESP_OK) && ok;
    } else if (handler_owned_) {
      ok = false;  // Never remove or reconfigure an unverified input owner.
    }
    portENTER_CRITICAL(&mux_);
    monitoring_ = false;
    portEXIT_CRITICAL(&mux_);
    if (tx_enabled_) {
      // IDF rmt_disable stops an active transmission and recycles its descriptor.
      // This also recovers a missing completion callback, without a reboot.
      last_error_ = rmt_disable(tx_);
      ok = (last_error_ == ESP_OK) && ok;
      if (last_error_ == ESP_OK) tx_enabled_ = false;
    }
    return gpio17_latch_low() && ok;
  }
  bool recover_idle() override {
    if (!release_cycle() || foreign_owner_) return false;
    fault_ = false;
    phase_ = 0; owned_interrupt_mask_ = 0; owned_interrupt_type_ = GPIO_INTR_DISABLE;
    slot_deadline_us_ = 0;
    portENTER_CRITICAL(&mux_);
    submitted_ = false; done_ = false; overflow_ = false;
    sequence_ = 0; last_edge_us_ = 0;
    portEXIT_CRITICAL(&mux_);
    return true;
  }
  bool begin_preflight() override {
    if (fault_ || foreign_owner_ || cycle_authorized_ || preflight_authorized_ || !safe_idle_low() ||
        tx_enabled_ || handler_owned_ || pad_attached_) return false;
    portENTER_CRITICAL(&mux_);
    submitted_ = false; done_ = false; overflow_ = false;
    sequence_ = 0; last_edge_us_ = 0;
    portEXIT_CRITICAL(&mux_);
    phase_ = 0; owned_interrupt_mask_ = 0; owned_interrupt_type_ = GPIO_INTR_DISABLE;
    slot_deadline_us_ = 0;
    last_error_ = ESP_OK; preflight_authorized_ = true;
    return true;
  }
  bool prepare_cycle() override {
    // Grant one explicit command without disturbing the continuous RX monitor.
    if (!preflight_authorized_ || phase_ != 7 || !monitoring_ || fault_ ||
        foreign_owner_ || cycle_authorized_ || tx_enabled_ || pad_attached_ ||
        !tx_ || !encoder_ || !gpio17_latch_low()) return false;
    submitted_ = done_ = false;
    cycle_authorized_ = true;
    return true;
  }
  bool release_cycle() override {
    const bool ok = safe_idle_low() && !foreign_owner_;
    if (ok) {
      cycle_authorized_ = preflight_authorized_ = false; fault_ = false;
      phase_ = 0; owned_interrupt_mask_ = 0;
    }
    return ok;
  }
  void accept_slot_boundary(int64_t deadline) override {
    slot_deadline_us_ = deadline;
  }
  Init initialize_one_step() override {
    if (fault_ || foreign_owner_ || !preflight_authorized_ || cycle_authorized_) return Init::Error;
    last_error_ = ESP_OK;
    switch (phase_++) {
      case 0: {
        const auto *end = reinterpret_cast<const uint8_t *>(this) + sizeof(*this) - 1;
        if (!esp_ptr_internal(this) || !esp_ptr_internal(end) ||
            !esp_ptr_in_iram(reinterpret_cast<const void *>(&edge_isr)) ||
            !esp_ptr_in_iram(reinterpret_cast<const void *>(&done_isr)) ||
            !esp_ptr_in_iram(reinterpret_cast<const void *>(&::esp_timer_get_time))) return fail();
        last_error_ = gpio_get_io_config(GPIO_NUM_16, &rx_before_);
        if (last_error_ != ESP_OK || !rx_before_.ie || rx_before_.oe ||
            rx_before_.pu || rx_before_.pd ||
            GPIO.pin[16].int_type != GPIO_INTR_DISABLE || GPIO.pin[16].int_ena != 0)
          return fail();
        break;
      }
      case 1:
        // Retain our own service across transactions; never adopt a foreign service.
        if (!service_owned_) {
          last_error_ = gpio_install_isr_service(ESP_INTR_FLAG_IRAM | ESP_INTR_FLAG_LEVEL1);
          if (last_error_ != ESP_OK) return fail();
          service_owned_ = true;
        }
        break;
      case 2:
        last_error_ = gpio_isr_handler_add(GPIO_NUM_16, &edge_isr, this);
        if (last_error_ != ESP_OK) return fail();
        handler_owned_ = true;
        last_error_ = gpio_intr_disable(GPIO_NUM_16);
        if (last_error_ != ESP_OK) return fail();
        last_error_ = gpio_set_intr_type(GPIO_NUM_16, GPIO_INTR_ANYEDGE);
        if (last_error_ != ESP_OK) return fail();
        owned_interrupt_type_ = GPIO_INTR_ANYEDGE;
        break;
      case 3:
        if (!tx_) {
          rmt_tx_channel_config_t config{};
          config.gpio_num = GPIO_NUM_17;
          config.clk_src = RMT_CLK_SRC_DEFAULT;
          config.resolution_hz = 1000000;
          config.mem_block_symbols = 64;
          config.trans_queue_depth = 1;
          config.intr_priority = 0;
          config.flags.init_level = 0;
          last_error_ = rmt_new_tx_channel(&config, &tx_);
          gpio_set_level(GPIO_NUM_17, 0);
          esp_rom_gpio_connect_out_signal(GPIO_NUM_17, SIG_GPIO_OUT_IDX, false, false);
          if (last_error_ != ESP_OK) return fail();
        }
        break;
      case 4:
        if (!encoder_) {
          rmt_copy_encoder_config_t config{};
          last_error_ = rmt_new_copy_encoder(&config, &encoder_);
          if (last_error_ != ESP_OK) return fail();
        }
        {
          rmt_tx_event_callbacks_t callbacks{};
          callbacks.on_trans_done = &done_isr;
          last_error_ = rmt_tx_register_event_callbacks(tx_, &callbacks, this);
          if (last_error_ != ESP_OK) return fail();
        }
        break;
      case 5:
        // Validate driver readiness detached, then leave TX disabled throughout
        // receive-only preflight. No waveform is submitted by initialization.
        last_error_ = rmt_enable(tx_);
        if (last_error_ != ESP_OK) return fail();
        tx_enabled_ = true;
        last_error_ = rmt_disable(tx_);
        if (last_error_ != ESP_OK) return fail();
        tx_enabled_ = false;
        break;
      case 6: {
        gpio_io_config_t after{};
        last_error_ = gpio_get_io_config(GPIO_NUM_16, &after);
        if (last_error_ != ESP_OK || !same_rx_config(rx_before_, after)) return fail();
        portENTER_CRITICAL(&mux_);
        monitoring_ = true;
        portEXIT_CRITICAL(&mux_);
        last_error_ = gpio_intr_enable(GPIO_NUM_16);
        if (last_error_ != ESP_OK) return fail();
        owned_interrupt_mask_ = GPIO.pin[16].int_ena;
        if (!owned_interrupt_mask_) return fail();
        return Init::Ready;
      }
      default: return fail();
    }
    return Init::Pending;
  }
  EdgeSnapshot edges() const override {
    EdgeSnapshot out;
    portENTER_CRITICAL(&mux_);
    out.sequence = sequence_; out.last_us = last_edge_us_; out.overflow = overflow_;
    out.valid = monitoring_ && !foreign_owner_ && !fault_;
    portEXIT_CRITICAL(&mux_);
    out.high = (REG_READ(GPIO_IN_REG) & (1U << 16)) != 0;
    return out;
  }
  bool submit(Command command) override {
    if (submitted_ || fault_ || foreign_owner_ || !cycle_authorized_ ||
        !preflight_authorized_ || phase_ != 7 || tx_enabled_ ||
        !gpio17_latch_low()) return false;
    const auto before = edges();
    if (!before.valid || before.high || before.overflow) return false;
    // Closed command set, not a caller-supplied raw waveform.
    const auto pulses = waveform(command);
    for (size_t i = 0; i < 9; ++i) {
      symbols_[i].level0 = 1; symbols_[i].duration0 = pulses[2 * i].us;
      symbols_[i].level1 = 0;
      symbols_[i].duration1 = i == 8 ? 1 : pulses[2 * i + 1].us;
    }
    last_error_ = rmt_tx_switch_gpio(tx_, GPIO_NUM_17, false);
    if (last_error_ != ESP_OK) return false;
    pad_attached_ = true;
    owned_output_route_ = REG_READ(GPIO_FUNC17_OUT_SEL_CFG_REG);
    last_error_ = rmt_enable(tx_);
    if (last_error_ != ESP_OK) return false;
    tx_enabled_ = true;
    const auto after = edges();
    const int64_t elapsed = now_us() - before.last_us;
    if (!after.valid || after.high || after.overflow ||
        after.sequence != before.sequence || after.last_us != before.last_us ||
        elapsed < policy_.target_after_end_us || elapsed > policy_.latest_after_end_us ||
        !policy_.timing_and_polarity_reviewed || slot_deadline_us_ <= 0 ||
        now_us() + policy_.reservation_us + policy_.margin_us > slot_deadline_us_) return false;
    rmt_transmit_config_t config{};
    config.loop_count = 0; config.flags.eot_level = 0; config.flags.queue_nonblocking = true;
    submitted_ = true;
    ++total_driver_calls_;
    last_error_ = rmt_transmit(tx_, encoder_, symbols_, sizeof(symbols_), &config);
    if (last_error_ != ESP_OK) { fault_ = true; return false; }
    return true;
  }
  Completion completion() const override {
    portENTER_CRITICAL(&mux_);
    const bool done = done_;
    portEXIT_CRITICAL(&mux_);
    return done ? Completion::Done : fault_ ? Completion::Error : Completion::Pending;
  }
  void foreign_input_owner(bool present) {
    foreign_owner_ = present;
  }
  esp_err_t last_error() const { return last_error_; }
  esp_err_t journal_error() const { return ESP_OK; }  // Legacy API field; journal unused.
  bool cycle_authorized() const { return cycle_authorized_; }
  bool preflight_authorized() const { return preflight_authorized_; }
  bool owns_service() const { return service_owned_; }
  bool owns_handler() const { return handler_owned_; }
  bool pad_attached() const { return pad_attached_; }
  bool owns_tx_channel() const { return tx_ != nullptr; }
  bool tx_enabled() const { return tx_enabled_; }
  unsigned initialization_step() const { return phase_; }
  unsigned owned_interrupt_mask() const { return owned_interrupt_mask_; }
  gpio_int_type_t owned_interrupt_type() const { return owned_interrupt_type_; }
  uint32_t total_driver_calls() const { return total_driver_calls_; }
  bool input_monitor_active() const {
    portENTER_CRITICAL(&mux_); const bool active = monitoring_; portEXIT_CRITICAL(&mux_);
    return active;
  }
  bool owned_output_route_confirmed() const {
    return pad_attached_ && (owned_output_route_ & GPIO_FUNC17_OUT_SEL_M) != SIG_GPIO_OUT_IDX &&
        REG_READ(GPIO_FUNC17_OUT_SEL_CFG_REG) == owned_output_route_;
  }
  static bool same_rx_config(const gpio_io_config_t &a, const gpio_io_config_t &b) {
    return a.fun_sel == b.fun_sel && a.sig_out == b.sig_out && a.drv == b.drv &&
        a.pu == b.pu && a.pd == b.pd && a.ie == b.ie && a.oe == b.oe &&
        a.oe_ctrl_by_periph == b.oe_ctrl_by_periph && a.oe_inv == b.oe_inv &&
        a.od == b.od && a.slp_sel == b.slp_sel;
  }
  static bool gpio17_latch_low() {
    return (REG_READ(GPIO_OUT_REG) & (1U << 17)) == 0 &&
        (REG_READ(GPIO_ENABLE_REG) & (1U << 17)) != 0 &&
        (REG_READ(GPIO_FUNC17_OUT_SEL_CFG_REG) & GPIO_FUNC17_OUT_SEL_M) == SIG_GPIO_OUT_IDX;
  }
 private:
  Init fail() { fault_ = true; return Init::Error; }
  static void IRAM_ATTR edge_isr(void *arg) {
    auto *self = static_cast<Adapter *>(arg);
    const int64_t now = esp_timer_get_time();
    portENTER_CRITICAL_ISR(&self->mux_);
    if (self->monitoring_) {
      if (self->sequence_ == UINT32_MAX) self->overflow_ = true;
      else self->sequence_ = self->sequence_ + 1;
      self->last_edge_us_ = now;
    }
    portEXIT_CRITICAL_ISR(&self->mux_);
  }
  static bool IRAM_ATTR done_isr(rmt_channel_handle_t, const rmt_tx_done_event_data_t *, void *arg) {
    auto *self = static_cast<Adapter *>(arg);
    portENTER_CRITICAL_ISR(&self->mux_); self->done_ = true; portEXIT_CRITICAL_ISR(&self->mux_);
    return false;
  }
  mutable portMUX_TYPE mux_ = portMUX_INITIALIZER_UNLOCKED;
  const Policy policy_;
  int64_t slot_deadline_us_ = 0;
  gpio_io_config_t rx_before_{};
  rmt_channel_handle_t tx_ = nullptr;
  rmt_encoder_handle_t encoder_ = nullptr;
  rmt_symbol_word_t symbols_[9]{};
  unsigned phase_ = 0, owned_interrupt_mask_ = 0;
  gpio_int_type_t owned_interrupt_type_ = GPIO_INTR_DISABLE;
  uint32_t owned_output_route_ = 0, total_driver_calls_ = 0;
  bool cycle_authorized_ = false, preflight_authorized_ = false;
  bool service_owned_ = false, handler_owned_ = false;
  bool tx_enabled_ = false, submitted_ = false, fault_ = false, foreign_owner_ = false;
  bool pad_attached_ = false;
  volatile bool monitoring_ = false, overflow_ = false, done_ = false;
  volatile uint32_t sequence_ = 0;
  volatile int64_t last_edge_us_ = 0;
  esp_err_t last_error_ = ESP_OK;
};
}  // namespace diesel1_prod
