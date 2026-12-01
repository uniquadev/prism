//-
// Copyright (c) 2026 Lorenzo Cipolletti
// Author: Lorenzo Cipolletti
//
// File: prism_numbergroup_native_tile_reader.sv
// Module: prism_numbergroup_native_tile_reader
// Description: One validated uniform native NumberGroup into 512-bit native tiles.
//
// SPDX-License-Identifier: Apache-2.0
// See LICENSE for the full license text.
//-

`timescale 1ns / 1ps

module prism_numbergroup_native_tile_reader (
    input  logic         clk,
    input  logic         rst_n,
    input  logic [31:0]  s_first_element,
    input  logic [15:0]  s_element_count,
    input  logic [7:0]   s_format,
    input  logic         s_start_valid,
    output logic         s_start_ready,
    output logic [15:0]  m_read_word_address,
    input  logic [511:0] s_read_word,
    input  logic [511:0] s_read_next_word,
    output logic [31:0]  m_tile_first_element,
    output logic [7:0]   m_tile_count,
    output logic [511:0] m_tile_bits,
    output logic [63:0]  m_tile_keep,
    output logic         m_tile_valid,
    input  logic         m_tile_ready,
    output logic         m_done_valid,
    input  logic         m_done_ready
);

  typedef enum logic [1:0] {IDLE, RUN, DONE} state_t;
  state_t state;

  // A tile covers 64 bytes of the vector in every native format, so only the
  // first tile of a frame can start inside it (at lane_start) and each tile
  // ends 64 bytes after the one before. What a tile needs is kept in
  // registers that advance with it, not computed again from an element index.
  logic [7:0] format_reg;
  logic [31:0] tile_first_reg;
  logic [15:0] remaining_reg;
  logic [15:0] next_base_reg;
  logic [5:0] lane_start_reg;
  logic [6:0] count_reg, lane_end_reg;
  logic [6:0] byte_start_reg, byte_end_reg;
  // Right shift, in bytes, that takes {next word, word, 64 free bytes} to the tile.
  logic [6:0] shift_reg;
  logic last_reg;
  logic [511:0] word_reg, next_word_reg;
  logic [511:0] shifted_bytes;

  function automatic logic [1:0] width_shift(input logic [7:0] format);
    return format == 8'h01 ? 2'd0 : format == 8'h02 || format == 8'h03 ? 2'd1 : 2'd2;
  endfunction

  logic [1:0] start_width, run_width;
  logic [6:0] start_capacity, start_room, start_count, start_byte, run_capacity, run_count;
  logic [5:0] start_lane;
  logic [15:0] run_remaining;
  logic start_last, run_last;

  assign start_width = width_shift(s_format);
  assign start_capacity = 7'd64 >> start_width;
  assign start_lane = s_first_element[5:0] & 6'(start_capacity - 7'd1);
  assign start_room = start_capacity - {1'b0, start_lane};
  assign start_last = s_element_count <= 16'(start_room);
  assign start_count = start_last ? s_element_count[6:0] : start_room;
  assign start_byte = 7'(start_lane) << start_width;

  assign run_width = width_shift(format_reg);
  assign run_capacity = 7'd64 >> run_width;
  assign run_remaining = remaining_reg - 16'(count_reg);
  assign run_last = run_remaining <= 16'(run_capacity);
  assign run_count = run_last ? run_remaining[6:0] : run_capacity;

  assign s_start_ready = state == IDLE;
  assign m_read_word_address = state == RUN ? 16'(next_base_reg >> 6) : 16'd0;
  assign m_tile_first_element = tile_first_reg;
  assign m_tile_count = {1'b0, count_reg};
  assign m_tile_valid = state == RUN;
  assign m_done_valid = state == DONE;
  always_comb
    for (integer lane = 0; lane < 64; lane++)
      m_tile_keep[lane] = 7'(lane) >= {1'b0, lane_start_reg} && 7'(lane) < lane_end_reg;

  assign shifted_bytes = 512'({next_word_reg, word_reg, 512'd0} >> {shift_reg, 3'b000});
  always_comb
    for (integer lane = 0; lane < 64; lane++)
      m_tile_bits[lane*8 +: 8] = 7'(lane) >= byte_start_reg && 7'(lane) < byte_end_reg
          ? shifted_bytes[lane*8 +: 8] : 8'd0;

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      state <= IDLE;
      format_reg <= '0;
      tile_first_reg <= '0;
      remaining_reg <= '0;
      next_base_reg <= '0;
      lane_start_reg <= '0;
      count_reg <= '0;
      lane_end_reg <= '0;
      byte_start_reg <= '0;
      byte_end_reg <= '0;
      shift_reg <= '0;
      last_reg <= 1'b0;
      word_reg <= '0;
      next_word_reg <= '0;
    end else begin
      case (state)
        IDLE: begin
          if (s_start_valid) begin
            format_reg <= s_format;
            tile_first_reg <= s_first_element - 32'(start_lane);
            remaining_reg <= s_element_count;
            // The values start at byte 60 of the frame.
            next_base_reg <= 16'd124 - 16'(start_byte);
            lane_start_reg <= start_lane;
            count_reg <= start_count;
            lane_end_reg <= 7'(start_lane) + start_count;
            byte_start_reg <= start_byte;
            byte_end_reg <= start_byte + 7'(start_count << start_width);
            shift_reg <= 7'd124 - start_byte;
            last_reg <= start_last;
            word_reg <= s_read_word;
            next_word_reg <= s_read_next_word;
            state <= s_element_count == 0 ? DONE : RUN;
          end
        end
        RUN: begin
          if (m_tile_ready) begin
            if (last_reg) state <= DONE;
            else begin
              tile_first_reg <= tile_first_reg + 32'(run_capacity);
              remaining_reg <= run_remaining;
              next_base_reg <= next_base_reg + 16'd64;
              lane_start_reg <= '0;
              count_reg <= run_count;
              lane_end_reg <= run_count;
              byte_start_reg <= '0;
              byte_end_reg <= 7'(run_count << run_width);
              shift_reg <= {1'b1, next_base_reg[5:0]};
              last_reg <= run_last;
              word_reg <= s_read_word;
              next_word_reg <= s_read_next_word;
            end
          end
        end
        DONE: begin
          if (m_done_ready) state <= IDLE;
        end
        default: state <= IDLE;
      endcase
    end
  end

endmodule
