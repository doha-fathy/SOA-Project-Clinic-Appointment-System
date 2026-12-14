<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<section class="card narrow">
  <h1>Appointment confirmed</h1>
  <div class="alert ok">Your appointment number is <strong>#<c:out value="${booking.appointment_id}"/></strong></div>

  <dl class="summary">
    <dt>Status</dt><dd><span class="badge ${booking.status}"><c:out value="${booking.status}"/></span></dd>
    <dt>Doctor</dt><dd><c:out value="${booking.doctor.name}"/></dd>
    <dt>Room</dt><dd><c:out value="${booking.doctor.room}"/></dd>
    <dt>Date</dt><dd><c:out value="${booking.slot.slot_date}"/></dd>
    <dt>Time</dt><dd><c:out value="${booking.slot.start_time}"/></dd>
    <dt>Total to pay</dt>
    <dd><fmt:formatNumber value="${booking.invoice.total}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</dd>
  </dl>

  <c:choose>
    <c:when test="${booking.notification == 'SENT'}">
      <div class="alert ok">A confirmation message was sent to you</div>
    </c:when>
    <c:otherwise>
      <div class="alert warn">Your booking is confirmed, but we could not send the confirmation message</div>
    </c:otherwise>
  </c:choose>

  <a class="btn" href="${ctx}/my-appointments">My appointments</a>
  <a class="btn secondary" href="${ctx}/doctors">Back to doctors</a>
</section>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
