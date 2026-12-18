package com.medibook.util;

import com.medibook.config.Config;

import java.util.HashMap;
import java.util.Map;

public final class Lookups {
    private final Map<String, ApiResponse> cache = new HashMap<>();

    public ApiResponse doctor(int id)  { return get(Config.doctorUrl() + "/api/doctors/" + id); }
    public ApiResponse slot(int id)    { return get(Config.doctorUrl() + "/api/slots/" + id); }
    public ApiResponse patient(int id) { return get(Config.patientUrl() + "/api/patients/" + id); }

    private ApiResponse get(String url) {
        return cache.computeIfAbsent(url, ApiClient::get);
    }
}
