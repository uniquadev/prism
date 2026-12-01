//-
// Copyright (c) 2026 Lorenzo Cipolletti
// Author: Lorenzo Cipolletti
//
// File: prism_numbergroup_frame_validator.sv
// Module: prism_numbergroup_frame_validator
// Description: Validates a complete DATA/RESULT frame before exposing its bytes.
//
// SPDX-License-Identifier: Apache-2.0
// See LICENSE for the full license text.
//-

`timescale 1ns / 1ps

module prism_numbergroup_frame_validator #(
    parameter int unsigned DATA_W = 512,
    parameter int unsigned MAX_MTU = 1500,
    parameter int unsigned PORT_INDEX = 0
) (
    input  logic                                  clk,
    input  logic                                  rst_n,
    input  logic [DATA_W-1:0]                     s_axis_tdata,
    input  logic [DATA_W/8-1:0]                   s_axis_tkeep,
    input  logic                                  s_axis_tlast,
    input  logic                                  s_axis_tuser,
    input  logic                                  s_axis_tvalid,
    output logic                                  s_axis_tready,
    input  logic [15:0]                           s_mtu,
    input  logic [15:0]                           s_kulisch_bits,
    output prism_pkg::prism_numbergroup_header_t  m_header,
    output logic [15:0]                           m_frame_bytes,
    output logic [4:0]                            m_format_mask,
    output logic                                  m_accept,
    output logic [2:0]                            m_error_code,
    output logic                                  m_valid,
    input  logic                                  m_ready,
    input  logic [15:0]                           m_read_address,
    output logic [7:0]                            m_read_data,
    input  logic [15:0]                           m_read_word_address,
    output logic [DATA_W-1:0]                     m_read_word_data,
    output logic [DATA_W-1:0]                     m_read_next_word_data,
    input  logic [15:0]                           m_copy_word_address,
    output logic [DATA_W-1:0]                     m_copy_word_data
);

  import prism_pkg::*;

  localparam int unsigned KEEP_W = DATA_W / 8;
  localparam int unsigned MAX_FRAME_BYTES = PRISM_ETH_HEADER_BYTES + MAX_MTU;
  localparam int unsigned FRAME_BEATS = (MAX_FRAME_BYTES + KEEP_W - 1) / KEEP_W;
  localparam int unsigned BEAT_INDEX_W = prism_clog2_safe(FRAME_BEATS);
  localparam int unsigned BYTE_W = $clog2(KEEP_W);
  localparam int unsigned HEADER_BYTES = PRISM_ETH_HEADER_BYTES
      + PRISM_CONTROL_WORD_BYTES + PRISM_DATA_HEADER_BYTES;

  typedef enum logic [2:0] {
    RX, CHECK_HEADER, GROUP_DESCRIPTOR, KULISCH_VALUE,
    GROUP_PADDING, ETHERNET_PADDING, REPORT
  } state_t;

  state_t state;
  logic [DATA_W-1:0] frame_words [0:FRAME_BEATS-1];
  logic [15:0] beat_index;
  logic [15:0] frame_bytes;
  logic receive_error;
  logic [15:0] mtu_reg;
  logic [15:0] kulisch_bits_reg;
  prism_numbergroup_header_t first_header;
  prism_numbergroup_header_t header_reg;
  logic accepted;
  logic [4:0] formats_seen;
  logic [2:0] error_code;
  logic [15:0] body_end;
  logic [15:0] cursor;
  logic [8:0] groups_seen;
  logic [16:0] elements_seen;
  logic [15:0] group_count;
  logic [15:0] group_width;
  logic [15:0] group_next_cursor;
  logic [15:0] group_last_word;
  logic [1:0] group_padding_bytes;
  // A descriptor is read, decoded, multiplied, added and checked in turn. The
  // first one is in the first beat of the frame: its steps run while the rest
  // of the frame arrives, and wait at STEP_CHECK for the header to be accepted.
  typedef enum logic [2:0] {
    STEP_END, STEP_READ, STEP_DECODE, STEP_MULTIPLY, STEP_ADD, STEP_CHECK
  } step_t;
  step_t step;
  logic [15:0] kulisch_width;
  logic [4:0] group_format_bit;
  logic group_malformed;
  logic [31:0] group_value_bytes;
  logic [31:0] group_end;
  logic [17:0] elements_sum;
  // Kulisch values are contiguous: their bytes are read in address order,
  // one per cycle, and checked one cycle after the read.
  logic [15:0] value_address;
  logic [15:0] element_index;
  logic [15:0] value_byte_index;
  logic reading_values;
  logic octet_valid, octet_first, octet_last, octet_ends_group;
  logic [7:0] octet;
  logic [7:0] value_tag;
  logic integer_nonzero;
  logic [15:0] ethernet_padding_index;
  logic [DATA_W-1:0] read_word;
  logic unused_parser_ready;
  logic unused_parser_valid;

  // The checks read the frame through this wire into a register. Vivado
  // 2022.1 silently drops a read of the memory made by a function called in
  // the clocked block (Synth 8-4767, "RAM read is not driven by RAM
  // register"): the byte is then a constant zero in the netlist.
  logic [15:0] check_address;
  logic [DATA_W-1:0] check_word;
  logic [31:0] descriptor;
  always_comb begin
    case (state)
      KULISCH_VALUE: check_address = value_address;
      GROUP_PADDING: check_address = group_last_word;
      ETHERNET_PADDING: check_address = ethernet_padding_index;
      default: check_address = cursor;
    endcase
  end
  assign check_word = int'(check_address) < MAX_FRAME_BYTES
      ? frame_words[check_address[BYTE_W +: BEAT_INDEX_W]] : '0;
  // Descriptors and the last bytes of a group are aligned to four bytes.
  always_ff @(posedge clk) begin
    octet <= check_word[{check_address[BYTE_W-1:0], 3'b000} +: 8];
    descriptor <= check_word[{check_address[BYTE_W-1:2], 5'b00000} +: 32];
  end

  prism_numbergroup_header_parser #(
      .DATA_W(DATA_W),
      .PORT_INDEX(PORT_INDEX)
  ) u_header_parser (
      .s_tdata(s_axis_tdata),
      .s_tkeep(s_axis_tkeep),
      .s_valid(s_axis_tvalid),
      .s_ready(unused_parser_ready),
      .m_header(first_header),
      .m_valid(unused_parser_valid),
      .m_ready(1'b1)
  );

  initial begin
    if (DATA_W != 512 || MAX_MTU < 576 || MAX_MTU > 9216) begin
      $fatal(1, "NumberGroup validator requires 512-bit AXI and a supported MTU");
    end
  end

  assign s_axis_tready = (state == RX);
  assign m_valid = (state == REPORT);
  assign m_header = header_reg;
  assign m_frame_bytes = frame_bytes;
  assign m_format_mask = formats_seen;
  assign m_accept = accepted;
  assign m_error_code = error_code;
  assign read_word = frame_words[m_read_address[BYTE_W +: BEAT_INDEX_W]];
  assign m_read_data = (m_valid && m_accept && m_read_address < frame_bytes)
      ? read_word[{m_read_address[BYTE_W-1:0], 3'b000} +: 8] : 8'h00;
  assign m_read_word_data = (m_valid && m_accept
      && int'(m_read_word_address) < FRAME_BEATS)
      ? frame_words[m_read_word_address[BEAT_INDEX_W-1:0]] : '0;
  assign m_read_next_word_data = (m_valid && m_accept
      && int'(m_read_word_address) + 1 < FRAME_BEATS)
      ? frame_words[BEAT_INDEX_W'(m_read_word_address + 16'd1)] : '0;
  assign m_copy_word_data = (m_valid && m_accept
      && int'(m_copy_word_address) < FRAME_BEATS)
      ? frame_words[m_copy_word_address[BEAT_INDEX_W-1:0]] : '0;

  always_ff @(posedge clk) begin : p_validator
    int unsigned received_bytes;
    logic [15:0] descriptor_count;
    logic [15:0] next_position;
    logic [7:0] unused_mask;

    if (!rst_n) begin
      state <= RX;
      beat_index <= '0;
      frame_bytes <= '0;
      receive_error <= 1'b0;
      mtu_reg <= '0;
      kulisch_bits_reg <= '0;
      header_reg <= '0;
      accepted <= 1'b0;
      formats_seen <= '0;
      error_code <= '0;
      body_end <= '0;
      cursor <= 16'(HEADER_BYTES);
      groups_seen <= '0;
      elements_seen <= '0;
      group_count <= '0;
      group_width <= '0;
      group_next_cursor <= '0;
      group_last_word <= '0;
      group_padding_bytes <= '0;
      step <= STEP_END;
      kulisch_width <= '0;
      group_format_bit <= '0;
      group_malformed <= 1'b0;
      group_value_bytes <= '0;
      group_end <= '0;
      elements_sum <= '0;
      value_address <= '0;
      reading_values <= 1'b0;
      octet_valid <= 1'b0;
      octet_first <= 1'b0;
      octet_last <= 1'b0;
      octet_ends_group <= 1'b0;
      element_index <= '0;
      value_byte_index <= '0;
      value_tag <= '0;
      integer_nonzero <= 1'b0;
      ethernet_padding_index <= '0;
    end else begin
      if (state == RX || state == CHECK_HEADER || state == GROUP_DESCRIPTOR) begin
        case (step)
          // The descriptor at the cursor is being read into its register.
          STEP_READ: step <= STEP_DECODE;
          STEP_DECODE: begin
            descriptor_count = {descriptor[23:16], descriptor[31:24]};
            group_count <= descriptor_count;
            case (descriptor[7:0])
              PRISM_FORMAT_INT8: begin
                group_width <= 16'd1; group_format_bit <= 5'b00001;
              end
              PRISM_FORMAT_FP16: begin
                group_width <= 16'd2; group_format_bit <= 5'b00010;
              end
              PRISM_FORMAT_BF16: begin
                group_width <= 16'd2; group_format_bit <= 5'b00100;
              end
              PRISM_FORMAT_FP32: begin
                group_width <= 16'd4; group_format_bit <= 5'b01000;
              end
              PRISM_FORMAT_KULISCH: begin
                group_width <= kulisch_width; group_format_bit <= 5'b10000;
              end
              default: begin
                group_width <= '0; group_format_bit <= '0;
              end
            endcase
            group_malformed <= descriptor[15:8] != 0 || descriptor_count == 0
                || !(descriptor[7:0] inside {PRISM_FORMAT_INT8, PRISM_FORMAT_FP16,
                    PRISM_FORMAT_BF16, PRISM_FORMAT_FP32, PRISM_FORMAT_KULISCH});
            step <= STEP_MULTIPLY;
          end
          STEP_MULTIPLY: begin
            group_value_bytes <= 32'(group_count) * 32'(group_width);
            elements_sum <= {1'b0, elements_seen} + {2'b0, group_count};
            step <= STEP_ADD;
          end
          STEP_ADD: begin
            group_end <= 32'(cursor) + 32'(PRISM_NUMBERGROUP_DESCRIPTOR_BYTES)
                + group_value_bytes;
            group_padding_bytes <= 2'b00 - group_value_bytes[1:0];
            step <= STEP_CHECK;
          end
          default: ;
        endcase
      end
      case (state)
        RX: begin
          if (s_axis_tvalid) begin
            received_bytes = $countones(s_axis_tkeep);
            if (beat_index == 0) begin
              elements_seen <= '0;
              step <= STEP_READ;
              header_reg <= first_header;
              mtu_reg <= s_mtu;
              kulisch_bits_reg <= s_kulisch_bits;
              kulisch_width <= 16'd1 + ((s_kulisch_bits + 16'd7) >> 3);
              formats_seen <= '0;
            end
            if (int'(beat_index) < FRAME_BEATS) begin
              for (integer lane = 0; lane < KEEP_W; lane++)
                frame_words[beat_index[BEAT_INDEX_W-1:0]][lane*8 +: 8]
                    <= s_axis_tkeep[lane] ? s_axis_tdata[lane*8 +: 8] : 8'd0;
            end
            // The length of the frame is checked once the frame is complete,
            // from the registered byte count, not beat by beat behind the adder.
            if (received_bytes == 0
                || !prism_keep_is_contiguous(s_axis_tkeep, KEEP_W)
                || (!s_axis_tlast && s_axis_tkeep != {KEEP_W{1'b1}})
                || s_axis_tuser || int'(beat_index) >= FRAME_BEATS) begin
              receive_error <= 1'b1;
            end
            frame_bytes <= 16'(int'(frame_bytes) + received_bytes);
            if (s_axis_tlast) begin
              state <= CHECK_HEADER;
            end else if (beat_index != 16'hFFFF) begin
              beat_index <= beat_index + 16'd1;
            end
          end
        end

        CHECK_HEADER: begin
          if (receive_error || frame_bytes < 60 || int'(frame_bytes) > MAX_FRAME_BYTES
              || !header_reg.fixed_header_valid) begin
            error_code <= 3'd1;
            accepted <= 1'b0;
            state <= REPORT;
          end else if (header_reg.ethertype != PRISM_ETHERTYPE
              || header_reg.version != 8'h20
              || (header_reg.packet_class != PRISM_OP_COL_DATA
                  && header_reg.packet_class != PRISM_OP_COL_RES)
              || ((header_reg.flags & ~(PRISM_DATA_FLAG_LAST
                  | PRISM_DATA_FLAG_ACCUMULATION_INEXACT)) != 0)
              || header_reg.reserved != 0
              || ((header_reg.flags & PRISM_DATA_FLAG_ACCUMULATION_INEXACT) != 0
                  ? (header_reg.flags != (PRISM_DATA_FLAG_LAST
                      | PRISM_DATA_FLAG_ACCUMULATION_INEXACT)
                      || header_reg.element_count != 0
                      || header_reg.group_count != 0
                      || header_reg.body_bytes != 0)
                  : (header_reg.element_count == 0 || header_reg.group_count == 0))
              || ({1'b0, header_reg.first_element} + 33'(header_reg.element_count))
                  > 33'h1_0000_0000) begin
            error_code <= 3'd2;
            accepted <= 1'b0;
            state <= REPORT;
          end else if (mtu_reg < 576 || int'(mtu_reg) > MAX_MTU
              || kulisch_bits_reg < 8 || kulisch_bits_reg > 4096
              || int'(header_reg.body_bytes) < 4 * int'(header_reg.group_count)
              || int'(header_reg.body_bytes) + PRISM_CONTROL_WORD_BYTES
                  + PRISM_DATA_HEADER_BYTES > int'(mtu_reg)
              || frame_bytes != ((HEADER_BYTES + int'(header_reg.body_bytes) < 60)
                  ? 16'd60 : 16'(HEADER_BYTES + int'(header_reg.body_bytes)))) begin
            error_code <= 3'd3;
            accepted <= 1'b0;
            state <= REPORT;
          end else begin
            body_end <= 16'(HEADER_BYTES + int'(header_reg.body_bytes));
            cursor <= 16'(HEADER_BYTES);
            octet_valid <= 1'b0;
            groups_seen <= '0;
            if ((header_reg.flags & PRISM_DATA_FLAG_ACCUMULATION_INEXACT) != 0) begin
              ethernet_padding_index <= 16'(HEADER_BYTES);
              state <= ETHERNET_PADDING;
            end else begin
              state <= GROUP_DESCRIPTOR;
            end
          end
        end

        GROUP_DESCRIPTOR: begin
          case (step)
            STEP_END: begin
              if (groups_seen == {1'b0, header_reg.group_count}) begin
                if (cursor != body_end
                    || elements_seen != {1'b0, header_reg.element_count}) begin
                  error_code <= 3'd4;
                  accepted <= 1'b0;
                  state <= REPORT;
                end else begin
                  ethernet_padding_index <= body_end;
                  state <= ETHERNET_PADDING;
                end
              end else if (int'(cursor) + PRISM_NUMBERGROUP_DESCRIPTOR_BYTES
                  > int'(body_end)) begin
                error_code <= 3'd4;
                accepted <= 1'b0;
                state <= REPORT;
              end else begin
                // The read of this cycle is already that of the descriptor.
                step <= STEP_DECODE;
              end
            end
            STEP_CHECK: begin
              step <= STEP_END;
              // The cursor is aligned, so the group ends at the next multiple of four.
              next_position = {group_end[15:2], 2'b00}
                  + (group_padding_bytes == 0 ? 16'd0 : 16'd4);
              if (group_malformed
                  || group_end + 32'(group_padding_bytes) > 32'(body_end)
                  || elements_sum > {2'b0, header_reg.element_count}) begin
                error_code <= 3'd4;
                accepted <= 1'b0;
                state <= REPORT;
              end else begin
                formats_seen <= formats_seen | group_format_bit;
                groups_seen <= groups_seen + 9'd1;
                elements_seen <= elements_sum[16:0];
                group_next_cursor <= next_position;
                group_last_word <= {group_end[15:2], 2'b00};
                value_address <= cursor + 16'(PRISM_NUMBERGROUP_DESCRIPTOR_BYTES);
                element_index <= '0;
                value_byte_index <= '0;
                integer_nonzero <= 1'b0;
                octet_valid <= 1'b0;
                if (group_format_bit[4]) begin
                  reading_values <= 1'b1;
                  state <= KULISCH_VALUE;
                end else if (group_padding_bytes != 0) begin
                  state <= GROUP_PADDING;
                end else begin
                  cursor <= next_position;
                end
              end
            end
            default: ;
          endcase
        end

        KULISCH_VALUE: begin
          octet_valid <= reading_values;
          octet_first <= value_byte_index == 0;
          octet_last <= value_byte_index + 16'd1 == group_width;
          octet_ends_group <= element_index + 16'd1 == group_count;
          if (reading_values) begin
            value_address <= value_address + 16'd1;
            if (value_byte_index + 16'd1 == group_width) begin
              value_byte_index <= '0;
              element_index <= element_index + 16'd1;
              if (element_index + 16'd1 == group_count) reading_values <= 1'b0;
            end else begin
              value_byte_index <= value_byte_index + 16'd1;
            end
          end
          if (octet_valid) begin
            unused_mask = 8'hFF << kulisch_bits_reg[2:0];
            if (octet_first) begin
              value_tag <= octet;
              integer_nonzero <= 1'b0;
              if (octet > 8'd5) begin
                error_code <= 3'd5;
                accepted <= 1'b0;
                state <= REPORT;
              end
            end else if (octet_last) begin
              if ((value_tag == 0 && !(integer_nonzero || octet != 0))
                  || (value_tag != 0 && (integer_nonzero || octet != 0))
                  || (value_tag == 0 && kulisch_bits_reg[2:0] != 0
                      && ((octet & unused_mask)
                          != (octet[kulisch_bits_reg[2:0] - 3'd1]
                              ? unused_mask : 8'h00)))) begin
                error_code <= 3'd5;
                accepted <= 1'b0;
                state <= REPORT;
              end else if (octet_ends_group) begin
                state <= GROUP_PADDING;
              end
            end else begin
              integer_nonzero <= integer_nonzero || octet != 0;
            end
          end
        end

        // The last word of the group is read, then its padding is checked.
        GROUP_PADDING: begin
          if (group_padding_bytes == 0) begin
            cursor <= group_next_cursor;
            state <= GROUP_DESCRIPTOR;
          end else if (step == STEP_END) begin
            step <= STEP_READ;
          end else begin
            step <= STEP_END;
            if (descriptor[31:24] != 0
                || (group_padding_bytes >= 2'd2 && descriptor[23:16] != 0)
                || (group_padding_bytes == 2'd3 && descriptor[15:8] != 0)) begin
              error_code <= 3'd4;
              accepted <= 1'b0;
              state <= REPORT;
            end else begin
              cursor <= group_next_cursor;
              state <= GROUP_DESCRIPTOR;
            end
          end
        end

        ETHERNET_PADDING: begin
          octet_valid <= ethernet_padding_index != frame_bytes;
          if (ethernet_padding_index != frame_bytes)
            ethernet_padding_index <= ethernet_padding_index + 16'd1;
          if (octet_valid && octet != 0) begin
            accepted <= 1'b0;
            error_code <= 3'd3;
            state <= REPORT;
          end else if (ethernet_padding_index == frame_bytes && !octet_valid) begin
            accepted <= 1'b1;
            error_code <= '0;
            state <= REPORT;
          end
        end

        REPORT: begin
          if (m_ready) begin
            state <= RX;
            beat_index <= '0;
            frame_bytes <= '0;
            receive_error <= 1'b0;
            accepted <= 1'b0;
            error_code <= '0;
            step <= STEP_END;
            cursor <= 16'(HEADER_BYTES);
            reading_values <= 1'b0;
            octet_valid <= 1'b0;
          end
        end
        default: state <= RX;
      endcase
    end
  end

endmodule
