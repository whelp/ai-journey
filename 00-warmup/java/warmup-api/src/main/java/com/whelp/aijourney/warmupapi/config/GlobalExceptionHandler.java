package com.whelp.aijourney.warmupapi.config;

import java.util.UUID;

import io.micrometer.tracing.TraceContext;
import io.micrometer.tracing.Tracer;
import org.slf4j.MDC;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.context.request.async.AsyncRequestNotUsableException;
import org.springframework.web.servlet.resource.NoResourceFoundException;
import com.whelp.aijourney.warmupapi.dto.ErrorResponse;
import lombok.extern.slf4j.Slf4j;

@RestControllerAdvice
@Slf4j
public class GlobalExceptionHandler {

    /**
     * 资源没找到单独处理为404
     *
     * @param e
     * @return
     */
    @ExceptionHandler(NoResourceFoundException.class)
    public ResponseEntity<Void> handle404Exception(Exception e) {
        return ResponseEntity.notFound().build();
    }


    /**
     * 客户端请求异常处理，统一处理为4xx
     *
     * @param e
     * @return
     */
    @ExceptionHandler({
            IllegalArgumentException.class,
            HttpMessageNotReadableException.class,
            MissingServletRequestParameterException.class,
            HttpRequestMethodNotSupportedException.class,
            MethodArgumentNotValidException.class
    })
    public ResponseEntity<ErrorResponse> handle4xxException(Exception e) {
        //1. 生成追踪ID
        String traceId = MDC.get("traceId");;

        //2. 记录完整堆栈到日志
        log.info("客户端请求参数错误：{}", e.getMessage(), e);

        //3. 通用400错误，兜底可用
        String code = "BAD_REQUEST";
        String message = "请求参数错误";

        //4. 具体异常采用不用的编码和消息提示。
        if (e instanceof HttpMessageNotReadableException) {
            code = "INVALID_INPUT";
            message = "JSON格式错误，请检查请求体";
        } else if (e instanceof MethodArgumentNotValidException) {
            code = "INVALID_INPUT";
            message = "参数校验失败: " + ((MethodArgumentNotValidException) e).getFieldError().getDefaultMessage();
        } else if (e instanceof HttpRequestMethodNotSupportedException) {
            code = "METHOD_NOT_ALLOWED";
            message = "请求方法不支持";
        } else if (e instanceof IllegalArgumentException) {
            code = "INVALID_INPUT";
            message = e.getMessage();
        }

        //5. 返回统一友好提示
        return ResponseEntity.badRequest()
                .body(new ErrorResponse(code, message, traceId));
    }

    /**
     * 异步请求客户端主动断开无法，服务端无法继续响应返回数据，只打印日志。
     *
     * @param e
     * @return
     */
    @ExceptionHandler(AsyncRequestNotUsableException.class)
    public void handleCancelException(Exception e) {
        log.warn("客户端不支持继续接收数据", e);
    }


    /**
     * 兜底异常处理，统一处理为500-系统级未知错误
     *
     * @param e
     * @return
     */
    @ExceptionHandler(Exception.class)
    public ResponseEntity<ErrorResponse> handleException(Exception e) {
        //1. 生成追踪ID
        String traceId = UUID.randomUUID().toString();

        //2. 记录完整堆栈到日志
        log.error("系统级内部错误「TraceId: {}」", traceId, e);

        //3. 返回统一友好提示
        return ResponseEntity.internalServerError()
                .body(new ErrorResponse("INTERNAL_SERVER_ERROR", HttpStatus.INTERNAL_SERVER_ERROR.getReasonPhrase(), traceId));
    }
}
