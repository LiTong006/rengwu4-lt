
    const {createApp, ref, onMounted, computed, watch} = Vue;

    createApp({
    delimiters: ['[[', ']]'],
    setup() {
    const isLogin = ref(true);
    const showPwd = ref(false);
    const rememberMe = ref(true);

    const colleges = ref([]);
    const classesByCollege = ref({});
    const loadingColleges = ref(false);

    const submitting = ref(false);
    const errorMsg = ref('');

    // 表单
    const form = ref({
    username: '',
    password: '',
    name: '',
    college: '',
        class_name: '',    // 新增班级字段
    student_id: '',
    role: 'student'
});

    // Toast
    let toastIns = null;
    const showToast = (msg, type = 'success') => {
    const el = document.getElementById('appToast');
    const body = document.getElementById('toastBody');
    body.textContent = msg;
    el.classList.remove('bg-success','bg-danger','bg-warning','bg-dark');
    el.classList.add(type === 'danger' ? 'bg-danger' : (type === 'warning' ? 'bg-warning' : 'bg-success'));
    toastIns = toastIns || new bootstrap.Toast(el, {delay: 2200});
    toastIns.show();
};

    // 是否可提交（基础校验）
    const canSubmit = computed(() => {
    if (!form.value.username || !form.value.password) return false;
    if (!isLogin.value) {
    if (!form.value.name || !form.value.college) return false;
    if (!form.value.class_name || !form.value.student_id) return false;
}
    return true;
});

    // 获取学院列表
    const fetchSettings = async () => {
    loadingColleges.value = true;
    try {
    const res = await axios.get('/api/settings/data');
    const data = res.data?.data || {};
    colleges.value = data.colleges || [];
    classesByCollege.value = data.classes_by_college || {};
} catch (e) {
    colleges.value = [];
    classesByCollege.value = {};
} finally {
    loadingColleges.value = false;
}
};

    const resetForm = () => {
    form.value = {username: '',
        password: '',
        name: '',
        college: '',
        class_name: '',
        student_id: '',
        role: 'student'
    };
    errorMsg.value = '';
    showPwd.value = false;
};

    const toggleMode = () => {
    isLogin.value = !isLogin.value;
    resetForm();
};

    const handleLogin = async () => {
    if (!form.value.username) return setError('请输入用户名/学号');
    if (!form.value.password) return setError('请输入密码');

    submitting.value = true;
    errorMsg.value = '';
    try {
    const res = await axios.post('/api/login', form.value);
    const payload = res.data || {};
    if (payload.code !== 200) throw new Error(payload.msg || '登录失败');
    const userData = payload.data || {};
    // 记住我：这里只示例保持与原逻辑一致（你现在是存 user 到 localStorage）
    localStorage.setItem('user', JSON.stringify(userData));
    showToast('登录成功', 'success');

    // 跳转
    const role = userData?.role;
    if (['super_admin', 'school_admin', 'college_admin'].includes(role)) location.href = '/dashboard';
    else location.href = '/';
} catch (e) {
    const msg = e.response?.data?.msg || e.message || '登录失败，请检查网络或接口';
    setError(msg);
    showToast('登录失败', 'danger');
} finally {
    submitting.value = false;
}
};

    const handleRegister = async () => {
    if (!form.value.username) return setError('请输入用户名/学号');
    if (!form.value.password) return setError('请输入密码');
    if (!form.value.name) return setError('请输入真实姓名');
    if (!form.value.college) return setError('请选择所属学院');
    if (!form.value.class_name) return setError('请输入真实班级');
    if (!form.value.student_id) return setError('输入学号');

    submitting.value = true;
    errorMsg.value = '';
    try {
    const res = await axios.post('/api/register', form.value);
    const payload = res.data || {};
    if (payload.code === 200) {
    showToast('注册成功，正在登录...', 'success');
    await handleLogin();
} else {
    setError(payload.msg || '注册失败');
    showToast('注册失败', 'danger');
}
} catch (e) {
    const msg = e.response?.data?.msg || e.message || '注册出错，请检查网络或接口';
    setError(msg);
    showToast('注册失败', 'danger');
} finally {
    submitting.value = false;
}
};

    const setError = (msg) => {
    errorMsg.value = msg;
};

    const submit = () => {
    if (submitting.value) return;
    isLogin.value ? handleLogin() : handleRegister();
};

    const availableClasses = computed(() => {
      const colName = form.value.college;
      if (!colName) return [];
      const col = colleges.value.find(c => c.name === colName);
      if (!col) return [];
      return classesByCollege.value[col.id] || [];
    });

    watch(() => form.value.college, () => {
      form.value.class_name = '';
    });

    onMounted(() => {
    fetchSettings();
});

    return {
    isLogin,
    showPwd,
    rememberMe,
    colleges,
    classesByCollege,
    availableClasses,
    loadingColleges,
    form,
    errorMsg,
    submitting,
    canSubmit,

    toggleMode,
    handleLogin,
    handleRegister,
    submit
};
}
}).mount('#app');
