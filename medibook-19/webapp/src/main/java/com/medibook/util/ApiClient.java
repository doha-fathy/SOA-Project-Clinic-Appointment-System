package com.medibook.util;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.google.gson.ToNumberPolicy;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;

public final class ApiClient {
    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3)).build();
    private static final Gson GSON = new GsonBuilder()
            .setObjectToNumberStrategy(ToNumberPolicy.LONG_OR_DOUBLE).create();

    private ApiClient() {}

    public static ApiResponse get(String url) {
        return send(base(url).GET().build());
    }

    public static ApiResponse post(String url, JsonObject body) {
        return send(base(url).POST(HttpRequest.BodyPublishers.ofString(json(body))).build());
    }

    public static ApiResponse put(String url, JsonObject body) {
        return send(base(url).PUT(HttpRequest.BodyPublishers.ofString(json(body))).build());
    }

    private static HttpRequest.Builder base(String url) {
        return HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(15))
                .header("Content-Type", "application/json")
                .header("Accept", "application/json");
    }

    private static String json(JsonObject body) {
        return GSON.toJson(body == null ? new JsonObject() : body);
    }

    private static ApiResponse send(HttpRequest req) {
        try {
            HttpResponse<String> r = CLIENT.send(req, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
            return new ApiResponse(r.statusCode(), parse(r.body()), false);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return ApiResponse.unavailable();
        } catch (IOException e) {
            return ApiResponse.unavailable();
        }
    }

    private static Object parse(String body) {
        if (body == null || body.isBlank()) return null;
        try {
            return GSON.fromJson(body, Object.class);
        } catch (Exception e) {
            return null;
        }
    }
}
