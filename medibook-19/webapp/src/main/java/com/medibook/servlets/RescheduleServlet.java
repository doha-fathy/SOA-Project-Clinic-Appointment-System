package com.medibook.servlets;

import com.google.gson.JsonObject;
import com.medibook.config.Config;
import com.medibook.util.ApiClient;
import com.medibook.util.ApiResponse;
import com.medibook.util.Web;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.*;

import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/reschedule")
public class RescheduleServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        Integer id = Web.positiveInt(req.getParameter("appointment_id"));
        if (id == null) {
            Web.showError(req, resp, 400, "Choose an appointment first.");
            return;
        }
        Map<String, Object> appointment = Web.loadOwnAppointment(req, resp, id);
        if (appointment == null) return;
        if (!"CONFIRMED".equals(appointment.get("status"))) {
            Web.showError(req, resp, 409, "Only confirmed appointments can be rescheduled.");
            return;
        }
        Integer doctorId = Web.asInt(appointment.get("doctor_id"));
        Integer slotId = Web.asInt(appointment.get("slot_id"));
        if (doctorId == null || slotId == null) {
            Web.showError(req, resp, 502, "The Appointment service sent an unexpected reply");
            return;
        }

        ApiResponse doctor = ApiClient.get(Config.doctorUrl() + "/api/doctors/" + doctorId);
        if (!doctor.isOk()) { Web.showError(req, resp, doctor); return; }
        ApiResponse current = ApiClient.get(Config.doctorUrl() + "/api/slots/" + slotId);
        if (!current.isOk()) { Web.showError(req, resp, current); return; }
        ApiResponse slots = ApiClient.get(Config.doctorUrl() + "/api/doctors/" + doctorId + "/slots");
        if (!slots.isOk()) { Web.showError(req, resp, slots); return; }

        Map<String, List<Map<String, Object>>> byDate = new LinkedHashMap<>();
        for (Map<String, Object> s : slots.list()) {
            byDate.computeIfAbsent(String.valueOf(s.get("slot_date")), k -> new ArrayList<>()).add(s);
        }
        req.setAttribute("appointment", appointment);
        req.setAttribute("doctor", doctor.map());
        req.setAttribute("currentSlot", current.map());
        req.setAttribute("slotsByDate", byDate);
        req.getRequestDispatcher("/WEB-INF/views/reschedule.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        Integer id = Web.positiveInt(req.getParameter("appointment_id"));
        Integer newSlotId = Web.positiveInt(req.getParameter("new_slot_id"));
        if (id == null || newSlotId == null) {
            Web.showError(req, resp, 400, "Choose an appointment and a new time first.");
            return;
        }
        Map<String, Object> appointment = Web.loadOwnAppointment(req, resp, id);
        if (appointment == null) return;
        if (!"CONFIRMED".equals(appointment.get("status"))) {
            Web.showError(req, resp, 409, "Only confirmed appointments can be rescheduled.");
            return;
        }

        // Friendly checks before calling the Appointment Service (it enforces the same rules)
        ApiResponse slot = ApiClient.get(Config.doctorUrl() + "/api/slots/" + newSlotId);
        if (!slot.isOk()) { Web.showError(req, resp, slot); return; }
        Integer slotDoctor = Web.asInt(slot.map().get("doctor_id"));
        if (slotDoctor == null || !slotDoctor.equals(Web.asInt(appointment.get("doctor_id")))) {
            Web.showError(req, resp, 400, "You can only move to another time with the same doctor.");
            return;
        }
        if (!"AVAILABLE".equals(slot.map().get("status"))) {
            Web.showError(req, resp, 409, "Sorry, this time has just been booked. Please choose another one.");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("new_slot_id", newSlotId);
        ApiResponse r = ApiClient.put(Config.appointmentUrl() + "/api/appointments/" + id + "/reschedule", body);
        if (!r.isOk()) {
            Web.showError(req, resp, r);
            return;
        }
        resp.sendRedirect(req.getContextPath() + "/my-appointments?rescheduled=1");
    }
}
