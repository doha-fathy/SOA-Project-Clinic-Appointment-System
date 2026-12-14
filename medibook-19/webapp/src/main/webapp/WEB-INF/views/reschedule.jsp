<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<h1>Reschedule appointment #<c:out value="${appointment.appointment_id}"/></h1>
<p class="lead">Choose a new time with the same doctor</p>

<section class="card">
  <dl class="summary">
    <dt>Doctor</dt><dd><c:out value="${doctor.name}"/></dd>
    <dt>Room</dt><dd><c:out value="${doctor.room}"/></dd>
    <dt>Current date</dt><dd><c:out value="${currentSlot.slot_date}"/></dd>
    <dt>Current time</dt><dd><c:out value="${currentSlot.start_time}"/></dd>
  </dl>
  <p class="hint">Your price does not change when you move to another time.</p>
</section>

<c:choose>
  <c:when test="${empty slotsByDate}">
    <div class="alert warn">This doctor has no other free times right now.</div>
  </c:when>
  <c:otherwise>
    <h2>Free times</h2>
    <c:forEach var="entry" items="${slotsByDate}">
      <section class="date-group">
        <h2 class="normal"><c:out value="${entry.key}"/></h2>
        <div class="slot-row">
          <c:forEach var="s" items="${entry.value}">
            <form class="inline" method="post" action="${ctx}/reschedule">
              <input type="hidden" name="appointment_id" value="${appointment.appointment_id}">
              <input type="hidden" name="new_slot_id" value="${s.slot_id}">
              <button class="slot" type="submit"><c:out value="${s.start_time}"/></button>
            </form>
          </c:forEach>
        </div>
      </section>
    </c:forEach>
  </c:otherwise>
</c:choose>
<p><a href="${ctx}/my-appointments">Back to my appointments</a></p>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
