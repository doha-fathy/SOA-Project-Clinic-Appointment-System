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

@WebServlet("/register")
public class RegisterServlet extends HttpServlet {
    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        JsonObject body = new JsonObject();
        body.addProperty("name", trim(req.getParameter("name")));
        body.addProperty("email", trim(req.getParameter("email")));
        body.addProperty("phone", trim(req.getParameter("phone")));
        body.addProperty("password", req.getParameter("password") == null ? "" : req.getParameter("password"));
        String plan = trim(req.getParameter("insurance_plan_code"));
        if (!plan.isEmpty())
            body.addProperty("insurance_plan_code", plan);

        ApiResponse r = ApiClient.post(Config.patientUrl() + "/api/patients/register", body);
        if (r.getStatus() == 201) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp?registered=1");
        } else {
            Web.showError(req, resp, r);
        }
    }

    private static String trim(String s) { return s == null ? "" : s.trim(); }
}
