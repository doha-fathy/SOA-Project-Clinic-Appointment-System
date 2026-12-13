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

@WebServlet("/quote")
public class QuoteServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        Integer doctorId = Web.positiveInt(req.getParameter("doctor_id"));
        Integer slotId = Web.positiveInt(req.getParameter("slot_id"));
        if (doctorId == null || slotId == null) {
            Web.showError(req, resp, 400, "Choose a doctor and a time first.");
            return;
        }

        ApiResponse slot = ApiClient.get(Config.doctorUrl() + "/api/slots/" + slotId);
        if (!slot.isOk()) {
            Web.showError(req, resp, slot);
            return;
        }
        Object slotDoctor = slot.map().get("doctor_id");
        if (!(slotDoctor instanceof Number) || ((Number) slotDoctor).intValue() != doctorId) {
            Web.showError(req, resp, 400, "That time does not belong to the chosen doctor.");
            return;
        }
        if (!"AVAILABLE".equals(slot.map().get("status"))) {
            Web.showError(req, resp, 409, "Sorry, this time has just been booked. Please choose another one.");
            return;
        }

        ApiResponse doctor = ApiClient.get(Config.doctorUrl() + "/api/doctors/" + doctorId);
        if (!doctor.isOk()) {
            Web.showError(req, resp, doctor);
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("patient_id", Web.patientId(req));
        body.addProperty("doctor_id", doctorId);
        ApiResponse quote = ApiClient.post(Config.billingUrl() + "/api/billing/quote", body);
        if (!quote.isOk()) {
            Web.showError(req, resp, quote);
            return;
        }

        req.setAttribute("doctor", doctor.map());
        req.setAttribute("slot", slot.map());
        req.setAttribute("quote", quote.map());
        req.getRequestDispatcher("/WEB-INF/views/book.jsp").forward(req, resp);
    }
}
