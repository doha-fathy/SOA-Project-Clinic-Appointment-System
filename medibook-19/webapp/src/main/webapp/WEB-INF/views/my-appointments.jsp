<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<h1>My appointments</h1>
<p class="lead">Your bookings, newest first</p>

<c:if test="${param.cancelled == '1'}"><div class="alert ok">Your appointment has been cancelled</div></c:if>
<c:if test="${param.rescheduled == '1'}"><div class="alert ok">Your appointment has been moved to the new time</div></c:if>

<c:choose>
  <c:when test="${empty appointments}">
    <div class="alert warn">You have no appointments yet.</div>
    <a class="btn" href="${ctx}/doctors">Find a doctor</a>
  </c:when>
  <c:otherwise>
    <div class="scroll">
      <table>
        <thead>
          <tr>
            <th class="num">Number</th>
            <th>Doctor</th>
            <th>Date</th>
            <th>Time</th>
            <th>Room</th>
            <th>Status</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <c:forEach var="a" items="${appointments}">
            <tr>
              <td class="num"><c:out value="${a.appointment_id}"/></td>
              <td><c:out value="${a.doctor_name}" default="-"/></td>
              <td><c:out value="${a.slot_date}" default="-"/></td>
              <td><c:out value="${a.start_time}" default="-"/></td>
              <td><c:out value="${a.room}" default="-"/></td>
              <td><span class="badge ${a.status}"><c:out value="${a.status}"/></span></td>
              <td class="actions">
                <c:if test="${a.status == 'CONFIRMED'}">
                  <a class="btn small secondary" href="${ctx}/reschedule?appointment_id=${a.appointment_id}">Reschedule</a>
                  <form class="inline cancel-form" method="post" action="${ctx}/cancel">
                    <input type="hidden" name="appointment_id" value="${a.appointment_id}">
                    <button class="btn small danger" type="button" onclick="confirmCancel(this.form, '${a.doctor_name}', '${a.slot_date}', '${a.start_time}')">
                      Cancel
                    </button>
                  </form>
                </c:if>
              </td>
            </tr>
          </c:forEach>
        </tbody>
      </table>
    </div>
  </c:otherwise>
</c:choose>
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<script>
  function confirmCancel(form, doctorName, slotDate, startTime) {
    Swal.fire({
      title: 'Cancel Appointment?',
      html: 'Are you sure you want to cancel your appointment with <b>' + doctorName + '</b> on <b>' + slotDate + '</b> at <b>' + startTime + '</b>?',
      icon: 'warning',
      showCancelButton: true,
      confirmButtonColor: '#dc2626',
      cancelButtonColor: '#6b7280',
      confirmButtonText: 'Yes, cancel it',
      cancelButtonText: 'Keep appointment',
      reverseButtons: true
    }).then(function(result) {
      if (result.isConfirmed) {
        form.submit();
      }
    });
  }
</script>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
