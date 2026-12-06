package com.medibook.config;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

public final class Config {
    private static final Properties P = new Properties();

    static {
        try (InputStream in = Config.class.getClassLoader().getResourceAsStream("config.properties")) {
            if (in == null) throw new IllegalStateException("config.properties not found on classpath");
            P.load(in);
        } catch (IOException e) {
            throw new ExceptionInInitializerError(e);
        }
    }

    private Config() {}

    public static int teamNumber()        { return Integer.parseInt(P.getProperty("team.number").trim()); }
    public static String clinicName()     { return "MediBook-" + teamNumber(); }
    public static String appointmentUrl() { return P.getProperty("appointment.url"); }
    public static String doctorUrl()      { return P.getProperty("doctor.url"); }
    public static String billingUrl()     { return P.getProperty("billing.url"); }
    public static String patientUrl()     { return P.getProperty("patient.url"); }
    public static String notificationUrl(){ return P.getProperty("notification.url"); }
}
