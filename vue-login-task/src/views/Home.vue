<template>
  <div class="home" style="text-align: center; padding: 20px;">
    <h1>首页</h1>

    
    <div v-if="!isLogin">
      <p>状态 1：当前未登录</p>
   
      <el-button type="primary" @click="$router.push('/login')">去登录</el-button>
    </div>

    <div v-else>
      <p>状态 2：欢迎回来，管理员！</p>
      <el-button type="danger" @click="logout">退出登录</el-button>
    </div>
  </div>
</template>

<script>
export default {
  name: "HomePage",
  computed: {
   
    isLogin() {
      return this.$store.state.isLogin;
    },
  },
  methods: {
    
    logout() {
      this.$store.commit("logout");
      this.$message.info("已退出登录");
    },
  },
};
</script>